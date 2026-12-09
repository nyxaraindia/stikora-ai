"""Plan -> voices -> render shots in parallel -> mix audio -> export MP4 (+SRT, manifest)."""
from __future__ import annotations
import os, sys, json, math, time, shutil, subprocess, copy
import numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed
from PIL import Image, ImageDraw
from . import spec as SPEC, tts, lipsync, audio as A, mixer
from .character import Character
from .presets import deep_merge
from .actor import ActorTrack
from .camera import Camera
from . import environments as E
from .environments import SW, SH
from .render import FrameRenderer, Post, QUALITY, BASE_H
from .subtitles import write_srt
from .util import stable_hash

def log(msg):
    print(msg, flush=True)

def ffmpeg_exe():
    return tts.ffmpeg_exe()

def settings_cfg(st, overrides=None):
    q = dict(QUALITY.get(st.get("quality", "standard"), QUALITY["standard"]))
    for k in ("width", "height", "fps"):
        if st.get(k):
            q[k] = int(st[k])
    q.update(overrides or {})
    q["style"] = st.get("style", "cinema")
    q["letterbox"] = bool(st.get("letterbox", False))
    q["subtitles"] = st.get("subtitles", True)
    q["volumes"] = st.get("volumes", {})
    q["w2"] = q["width"] - q["width"] % 2
    q["h2"] = q["height"] - q["height"] % 2
    q["width"], q["height"] = q["w2"], q["h2"]
    return q

# ------------------------------------------------------------------ planning
class Plan:
    def __init__(self, spec, outdir, project_dir=None, overrides=None, synth=True, workers=None):
        self.raw = spec
        self.spec, self.issues = SPEC.normalize(spec, project_dir)
        self.outdir = outdir
        self.cfg = settings_cfg(self.spec["settings"], overrides)
        self.synth = synth
        self.chars = {cid: Character(c, cid) for cid, c in self.spec["characters"].items()}
        self.cache = os.path.join(outdir, "cache")
        self.shots = []         # flat resolved shots
        self.scenes = []
        self.errors = [i for i in self.issues if i["level"] == "error"]
        self.workers = workers

    def resolve(self):
        fps = self.cfg["fps"]
        t_global = 0.0
        for sc in self.spec["scenes"]:
            env = dict(sc["environment"])
            env_kind = env.get("type", "street")
            scene_costumes = sc.get("costumes", {})
            s_plan = dict(id=sc["id"], env=env, music=sc.get("music"), ambience=sc.get("ambience"), shots=[], t0=t_global, title=sc.get("title"))
            for sh in sc["shots"]:
                cast = copy.deepcopy(sh.get("cast", {}))
                n_c = len(cast)
                for i, (cid, c) in enumerate(cast.items()):
                    c.setdefault("x", round((i + 1) / (n_c + 1), 3))
                # costume resolution: scene costumes < cast wear/outfit
                chars_used = {}
                for cid, c in cast.items():
                    base = self.spec["characters"].get(cid, {})
                    spec_c = copy.deepcopy(base)
                    wear = c.get("wear") or scene_costumes.get(cid)
                    if isinstance(wear, str) and wear in base.get("wardrobe", {}):
                        spec_c["outfit"] = deep_merge(spec_c.get("outfit", {}), base["wardrobe"][wear])
                    elif isinstance(wear, dict):
                        spec_c["outfit"] = deep_merge(spec_c.get("outfit", {}), wear)
                    if isinstance(c.get("outfit"), dict):
                        spec_c["outfit"] = deep_merge(spec_c.get("outfit", {}), c["outfit"])
                    if c.get("held"):
                        spec_c.setdefault("outfit", {})["held"] = c["held"] if isinstance(c["held"], dict) else {"type": c["held"]}
                    spec_c.pop("wardrobe", None)
                    chars_used[cid] = spec_c
                # dialogue timeline
                cursor, lines = 0.0, []
                for d in sh.get("dialogue", []):
                    sp = d["speaker"]
                    voice = dict(self.spec["voices"].get(sp, self.spec["voices"]["narrator"]))
                    for k in ("rate", "pitch", "voice", "gender", "provider"):
                        if k in d:
                            voice[k] = d[k]
                    if self.synth:
                        r = tts.synthesize(d["text"], voice, self.cache, log)
                        dur, path, prov = r["duration"], r["path"], r["provider"]
                        x, sr = A.read_wav(path)
                        mouth = lipsync.analyze(x, sr, fps) if sp != "narrator" else None
                    else:
                        dur, path, prov, mouth = tts.estimate_duration(d["text"], float(voice.get("rate", 1.0))), None, "estimate", None
                    t0 = float(d["at"]) if d.get("at") is not None else cursor + float(d.get("pause", 0.3 if not lines else 0.2))
                    t1 = t0 + dur
                    lines.append(dict(speaker=sp, text=d["text"], emotion=d.get("emotion"), t0=t0, t1=t1, path=path, provider=prov, mouth=mouth, volume=d.get("volume", 1.0)))
                    cursor = t1
                end = max([l["t1"] for l in lines] + [0.0])
                dur = float(sh.get("duration") or 0)
                if lines:
                    dur = max(dur, end + float(sh.get("tail", 0.5)))
                if sh.get("clip") and not dur:
                    dur = 3.0
                if not dur:
                    dur = 3.0
                dur = math.ceil(dur * fps - 1e-6) / fps
                shot = dict(sh)
                shot.update(id=sh["id"], duration=dur, cast=cast, lines=lines, chars=chars_used, env=env, scene=sc["id"],
                            offset=t_global - s_plan["t0"], t_global=t_global, frames=int(round(dur * fps)))
                s_plan["shots"].append(shot)
                self.shots.append(shot)
                t_global += dur
            s_plan["dur"] = t_global - s_plan["t0"]
            self.scenes.append(s_plan)
        self.total = t_global
        return self

# ------------------------------------------------------------------ render worker
_ENV_CACHE = {}

def _scene_for(env):
    key = stable_hash(env)
    if key not in _ENV_CACHE:
        if len(_ENV_CACHE) > 6:
            _ENV_CACHE.clear()
        _ENV_CACHE[key] = E.build(env.get("type", "street"), env)
    return _ENV_CACHE[key]

def build_tracks(shot, scene, cfg):
    dur = shot["duration"]
    names = {cid: c.get("x", 0.5) * SW for cid, c in shot["cast"].items()}
    gy = scene.ground * SH
    tracks = {}
    chars = {cid: Character(spec, cid) for cid, spec in shot["chars"].items()}
    for cid, cast in shot["cast"].items():
        lines = [l for l in shot["lines"] if l["speaker"] == cid]
        tr = ActorTrack(cid, chars[cid], cast, dur, gy, BASE_H, dialogue=lines, names=names)
        tracks[cid] = tr
    mouths = {}
    for l in shot["lines"]:
        if l.get("mouth"):
            mouths.setdefault(l["speaker"], []).append(l)
    fps = cfg["fps"]
    def mouth_fn(cid, t):
        for l in mouths.get(cid, []):
            if l["t0"] <= t <= l["t1"]:
                i = int((t - l["t0"]) * fps)
                m = l["mouth"]
                return m[i] if 0 <= i < len(m) else (0.0, 1.0)
        return None
    for tr in tracks.values():
        tr.mouth_fn = mouth_fn
    return tracks

class Sink:
    def __init__(self, path, cfg, ffmpeg, codec_args):
        self.path, self.cfg = path, cfg
        w, h, fps = cfg["width"], cfg["height"], cfg["fps"]
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an"] + codec_args + [path]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, img):
        self.p.stdin.write(img.tobytes())

    def close(self):
        self.p.stdin.close()
        rc = self.p.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed for {self.path}")

class PngSink:
    def __init__(self, folder):
        os.makedirs(folder, exist_ok=True)
        self.folder, self.i = folder, 0

    def write(self, img):
        img.save(os.path.join(self.folder, f"{self.i:05d}.png"))
        self.i += 1

    def close(self):
        pass

def codec_args(cfg):
    crf = {"draft": 28, "lite": 25, "standard": 21, "high": 19, "ultra": 17}.get(cfg.get("quality_name", "standard"), 21)
    return ["-c:v", "libx264", "-preset", cfg.get("preset", "veryfast"), "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]

def shot_hash(shot, cfg):
    d = {k: v for k, v in shot.items() if k not in ("lines",)}
    d["lines"] = [{k: v for k, v in l.items() if k not in ("mouth", "path")} | {"path": os.path.basename(l["path"] or "")} for l in shot["lines"]]
    d["cfg"] = {k: v for k, v in cfg.items() if k not in ("volumes",)}
    return stable_hash(d)

def render_shot_task(task):
    shot, cfg, outdir, use_png = task["shot"], task["cfg"], task["outdir"], task["png"]
    t0 = time.time()
    clips = os.path.join(outdir, "clips")
    os.makedirs(clips, exist_ok=True)
    h = shot_hash(shot, cfg)
    out = os.path.join(clips, f"{shot['id']}_{h}.mp4")
    if shot.get("clip"):
        return _external_clip(shot, cfg, out, task["ffmpeg"], t0)
    if os.path.exists(out) and not use_png:
        return dict(id=shot["id"], path=out, secs=0.0, cached=True)
    scene = _scene_for(shot["env"])
    tracks = build_tracks(shot, scene, cfg)
    cam = Camera(shot.get("camera"), shot["duration"], tracks, pad=scene.pad, ground=scene.ground, H=BASE_H, seed=shot["id"])
    subs = [(l["t0"], l["t1"], l["text"], l["speaker"]) for l in shot["lines"]] if cfg.get("subtitles", True) else []
    title = shot.get("title")
    if isinstance(title, str):
        title = {"text": title}
    post = Post(cfg["width"], cfg["height"], cfg["style"])
    r = FrameRenderer(shot, scene, tracks, cam, cfg, post, subs=subs, fx=shot.get("fx", []), title=title)
    fps = cfg["fps"]
    tmp = out + ".part.mp4"
    sink = PngSink(os.path.join(outdir, "frames", shot["id"])) if use_png else Sink(tmp, cfg, task["ffmpeg"], codec_args(cfg))
    for i in range(shot["frames"]):
        sink.write(r.frame(i / fps))
    sink.close()
    if not use_png:
        os.replace(tmp, out)
    return dict(id=shot["id"], path=out, secs=time.time() - t0, cached=False)

def _external_clip(shot, cfg, out, ff, t0):
    w, h, fps, d = cfg["width"], cfg["height"], cfg["fps"], shot["duration"]
    vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps={fps},tpad=stop_mode=clone:stop_duration={d}"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", shot["clip"], "-vf", vf, "-t", str(d), "-an"] + codec_args(cfg) + [out], check=True)
    return dict(id=shot["id"], path=out, secs=time.time() - t0, cached=False)

# ------------------------------------------------------------------ audio
def render_audio(plan: Plan, path):
    cfg = plan.cfg
    import wave
    w = wave.open(path, "wb")
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(A.SR)
    streams = {}
    cum = 0.0
    prev_mood = None
    default_music = plan.spec["settings"].get("music")
    for sc in plan.scenes:
        env = sc["env"]
        scene = _scene_for(env)
        mu = sc["music"] if sc["music"] is not None else ({"mood": default_music} if default_music else None)
        mood = (mu or {}).get("mood")
        stream = None
        if mood and mood != "none":
            key = mood
            if key not in streams:
                streams[key] = A.MusicStream(mood, seed=plan.spec["settings"].get("seed", 0))
            stream = streams[key]
        vol = float((mu or {}).get("volume", plan.cfg.get("volumes", {}).get("music", 0.30)))
        amb = sc["ambience"] if sc["ambience"] is not None else scene.ambience
        sh_inputs = []
        for sh in sc["shots"]:
            tracks = build_tracks(sh, scene, cfg)
            surface = env.get("surface", scene.surface)
            sh_inputs.append(dict(offset=sh["offset"], dur=sh["duration"], dialogue=[l for l in sh["lines"] if l["path"]], sfx=sh.get("sfx", []),
                                  auto=mixer.auto_sfx(tracks, surface, cfg["fps"]) if sh.get("auto_sfx", True) else []))
        out = mixer.mix_scene(sc["dur"], sc["t0"], sh_inputs, cfg, amb, stream, vol if stream else 0, env.get("weather"), env.get("surface", scene.surface))
        out = mixer.finalize(out)
        fade = int(0.04 * A.SR)
        if cum == 0 and len(out) > fade:
            out[:fade] *= np.linspace(0, 1, fade)[:, None]
        w.writeframes((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())
        cum += sc["dur"]
    w.close()

# ------------------------------------------------------------------ top-level
def run(spec, outdir, project_dir=None, overrides=None, workers=None, png=False, only=None, json_out=False):
    os.makedirs(outdir, exist_ok=True)
    plan = Plan(spec, outdir, project_dir, overrides, synth=True)
    for i in plan.issues:
        log(f"[{i['level']}] {i['where']}: {i['msg']}")
    if plan.errors:
        raise SystemExit("Fix the errors above, then run again.")
    t0 = time.time()
    log("planning + voices...")
    plan.resolve()
    provs = sorted({l["provider"] for s in plan.shots for l in s["lines"]})
    if provs:
        log(f"voice providers used: {', '.join(provs)}")
    if "blip" in provs:
        log("note: 'blip' is the built-in retro voice (not real speech). For natural speech: pip install edge-tts (online) or install espeak-ng / piper.")
    ff = ffmpeg_exe()
    if not ff and not png:
        log("ffmpeg not found -> writing PNG frames + audio.wav instead. Install ffmpeg (or `pip install imageio-ffmpeg`) for MP4 export.")
        png = True
    shots = [s for s in plan.shots if not only or s["id"] in only]
    n_workers = workers or max(1, min(os.cpu_count() or 1, 8))
    tasks = [dict(shot=s, cfg=dict(plan.cfg, quality_name=plan.spec["settings"].get("quality", "standard")), outdir=outdir, png=png, ffmpeg=ff) for s in shots]
    results = {}
    log(f"rendering {len(tasks)} shots, {plan.total:.1f}s of video, {plan.cfg['width']}x{plan.cfg['height']}@{plan.cfg['fps']}fps, {n_workers} worker(s)")
    if n_workers == 1 or len(tasks) == 1:
        for k, t in enumerate(tasks, 1):
            r = render_shot_task(t)
            results[r["id"]] = r
            log(f"[{k}/{len(tasks)}] {r['id']} {'(cached) ' if r['cached'] else ''}{r['secs']:.1f}s")
    else:
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            futs = {ex.submit(render_shot_task, t): t for t in tasks}
            for k, f in enumerate(as_completed(futs), 1):
                r = f.result()
                results[r["id"]] = r
                log(f"[{k}/{len(tasks)}] {r['id']} {'(cached) ' if r['cached'] else ''}{r['secs']:.1f}s")
    audio_path = os.path.join(outdir, "audio.wav")
    log("mixing audio (dialogue + sfx + ambience + music)...")
    render_audio(plan, audio_path)
    cues = [(s["t_global"] + l["t0"], s["t_global"] + l["t1"], l["text"], l["speaker"]) for s in plan.shots for l in s["lines"]]
    write_srt(cues, os.path.join(outdir, "subtitles.srt"))
    write_srt(cues, os.path.join(outdir, "subtitles.vtt"), vtt=True)
    manifest = dict(title=plan.spec["title"], duration=plan.total, size=[plan.cfg["width"], plan.cfg["height"]], fps=plan.cfg["fps"],
                    shots=[dict(id=s["id"], scene=s["scene"], start=s["t_global"], duration=s["duration"], lines=[{k: v for k, v in l.items() if k not in ("mouth",)} for l in s["lines"]]) for s in plan.shots],
                    characters={cid: ch.fp for cid, ch in plan.chars.items()}, voice_providers=provs)
    final = None
    if not png and not only:
        lst = os.path.join(outdir, "clips.txt")
        with open(lst, "w") as f:
            for s in plan.shots:
                f.write("file '" + results[s["id"]]["path"].replace("\\", "/").replace("'", "'\\''") + "'\n")
        silent = os.path.join(outdir, "video_silent.mp4")
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in plan.spec["title"]).strip("_") or "film"
        final = os.path.join(outdir, f"{safe}.mp4")
        subprocess.run([ff, "-y", "-loglevel", "error", "-i", silent, "-i", audio_path, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
        os.remove(silent)
    with open(os.path.join(outdir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, default=str)
    log(f"done in {time.time() - t0:.1f}s")
    if final:
        log(f"OUTPUT: {final}")
    else:
        log(f"OUTPUT: {outdir} (frames/ + audio.wav)")
    return dict(output=final, outdir=outdir, duration=plan.total, shots=len(shots))

# ------------------------------------------------------------------ previews
def preview(spec, out_png, shot_id=None, at=None, quality="draft", project_dir=None):
    plan = Plan(spec, os.path.dirname(os.path.abspath(out_png)), project_dir, dict(QUALITY[quality], ), synth=False).resolve()
    if plan.errors:
        raise SystemExit("; ".join(f"{e['where']}: {e['msg']}" for e in plan.errors))
    shot = next((s for s in plan.shots if s["id"] == shot_id), plan.shots[0]) if shot_id else plan.shots[0]
    img = _frame(shot, plan, at if at is not None else shot["duration"] / 2)
    img.save(out_png)
    return out_png

def _frame(shot, plan, t):
    scene = _scene_for(shot["env"])
    tracks = build_tracks(shot, scene, plan.cfg)
    cam = Camera(shot.get("camera"), shot["duration"], tracks, pad=scene.pad, H=BASE_H, seed=shot["id"])
    subs = [(l["t0"], l["t1"], l["text"], l["speaker"]) for l in shot["lines"]]
    r = FrameRenderer(shot, scene, tracks, cam, plan.cfg, Post(plan.cfg["width"], plan.cfg["height"], plan.cfg["style"]), subs=subs, fx=shot.get("fx", []), title=shot.get("title") if isinstance(shot.get("title"), dict) else ({"text": shot["title"]} if shot.get("title") else None))
    return r.frame(t)

def sheet(spec, out_png, cols=3, project_dir=None):
    """Storyboard contact sheet: one frame per shot with captions."""
    plan = Plan(spec, os.path.dirname(os.path.abspath(out_png)), project_dir, dict(QUALITY["draft"]), synth=False).resolve()
    if plan.errors:
        raise SystemExit("; ".join(f"{e['where']}: {e['msg']}" for e in plan.errors))
    from .fonts import get_font
    tw, th = 480, 270 + 54
    rows = math.ceil(len(plan.shots) / cols)
    im = Image.new("RGB", (cols * tw, rows * th), (18, 18, 24))
    d = ImageDraw.Draw(im)
    f = get_font(15)
    for i, s in enumerate(plan.shots):
        fr = _frame(s, plan, s["duration"] * 0.55).resize((tw - 8, 270 - 0))
        x, y = (i % cols) * tw + 4, (i // cols) * th + 4
        im.paste(fr, (x, y))
        cap = f"{s['id']}  {s['duration']:.1f}s  {s['scene']}"
        d.text((x + 4, y + 276), cap, font=f, fill=(240, 220, 120))
        if s["lines"]:
            d.text((x + 4, y + 296), (s["lines"][0]["speaker"] + ": " + s["lines"][0]["text"])[:62], font=f, fill=(210, 210, 220))
    im.save(out_png)
    return out_png

def character_sheet(spec, out_png, project_dir=None):
    """Reference sheet + lock file: same character in several poses/emotions (consistency proof)."""
    from .draw import Tile
    from .face import emotion_state
    from . import motions as M
    from .fonts import get_font
    s, issues = SPEC.normalize(spec, project_dir)
    chars = {cid: Character(c, cid) for cid, c in s["characters"].items()}
    poses = [("idle", "neutral"), ("talk", "happy"), ("walk", "neutral"), ("think", "thinking"), ("cheer", "joy"), ("scared", "scared"), ("sit", "neutral"), ("fight_stance", "angry")]
    H = 300
    cw, ch_h = 250, 400
    im = Image.new("RGB", (cw * len(poses), (ch_h + 60) * len(chars)), (238, 232, 216))
    d = ImageDraw.Draw(im)
    f = get_font(20)
    lock = {}
    for r, (cid, ch) in enumerate(chars.items()):
        lock[cid] = ch.fp
        d.text((10, r * (ch_h + 60) + 8), f"{ch.name}  [{cid}]  lock:{ch.fp}", font=f, fill=(30, 30, 40))
        for c, (act, emo) in enumerate(poses):
            tile = Tile(0, 0, cw, ch_h, 1.0)
            pose = M.sample(act, 0.6, 2.0, {"phase": 0.25})
            ch.draw(tile, (cw * 0.5, ch_h - 30), 1, pose, emotion_state(emo), H)
            tile.img.convert("RGBA")
            im.paste(tile.img.convert("RGB"), (c * cw, r * (ch_h + 60) + 50), tile.img.split()[3])
    im.save(out_png)
    lock_path = os.path.splitext(out_png)[0] + ".lock.json"
    with open(lock_path, "w") as fh:
        json.dump(lock, fh, indent=2)
    return out_png, lock_path

def estimate(spec, project_dir=None):
    plan = Plan(spec, ".", project_dir, None, synth=False).resolve()
    import time as _t
    fps = plan.cfg["fps"]
    heavy = max(plan.shots, key=lambda s: len(s["cast"]))
    t0 = _t.time()
    for i in range(3):
        _frame(heavy, plan, heavy["duration"] * i / 3)
    per = (_t.time() - t0) / 3
    n = os.cpu_count() or 1
    total_frames = sum(s["frames"] for s in plan.shots)
    return dict(video_seconds=round(plan.total, 1), frames=total_frames, sec_per_frame=round(per, 3),
                est_render_minutes_1core=round(total_frames * per / 60, 1), est_render_minutes_parallel=round(total_frames * per / 60 / max(1, min(n, 8)), 1),
                cpu_cores=n, shots=len(plan.shots), within_10_minutes=plan.total <= 600.5)
