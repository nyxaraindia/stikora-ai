"""Project spec: load JSON / .stk screenplay / YAML, normalise, lint with fix hints."""
from __future__ import annotations
import json, os, re, shlex, difflib, copy
from . import catalog as CAT
from .presets import load_named, deep_merge, PRESETS

# ---------------------------------------------------------------- .stk screenplay (easy for small models)
def _kv(tokens):
    pos, kv = [], {}
    for t in tokens:
        if "=" in t and not t.startswith('"'):
            k, v = t.split("=", 1)
            kv[k.strip().lower()] = v
        else:
            pos.append(t)
    return pos, kv

def _num(v):
    try:
        f = float(v)
        return int(f) if f.is_integer() and "." not in v else f
    except Exception:
        return v

def _item(v):
    """'hoodie:purple:white' -> {type,color,trim}"""
    parts = v.split(":")
    d = {"type": parts[0]}
    if len(parts) > 1 and parts[1]:
        d["color"] = parts[1]
    if len(parts) > 2 and parts[2]:
        d["trim"] = parts[2]
    return d

def parse_stk(text: str) -> dict:
    spec = {"title": "Untitled", "settings": {}, "characters": {}, "voices": {}, "scenes": []}
    scene, shot = None, None
    for ln, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        m = re.match(r'^([\w\-\.]+)\s*:\s*"(.*)"\s*(?:\((\w+)\))?\s*(.*)$', line)
        if m and shot is not None and m.group(1).upper() not in ("TITLE", "STYLE", "QUALITY"):
            who, txt, emo, rest = m.groups()
            d = {"speaker": who.lower(), "text": txt}
            if emo:
                d["emotion"] = emo
            _, kv = _kv(shlex.split(rest)) if rest else ([], {})
            for k, v in kv.items():
                d[k] = _num(v)
            shot.setdefault("dialogue", []).append(d)
            continue
        try:
            toks = shlex.split(line)
        except ValueError:
            toks = line.split()
        head = toks[0].upper().rstrip(":")
        pos, kv = _kv(toks[1:])
        if head in ("TITLE",):
            spec["title"] = " ".join(pos) if pos else kv.get("text", "Untitled")
        elif head in ("STYLE", "QUALITY", "LANGUAGE", "FPS", "LETTERBOX", "SUBTITLES", "WIDTH", "HEIGHT"):
            val = pos[0] if pos else kv.get("value")
            spec["settings"][head.lower()] = _num(val) if head in ("FPS", "WIDTH", "HEIGHT") else (val.lower() in ("1", "true", "yes", "on") if head in ("LETTERBOX", "SUBTITLES") else val)
        elif head == "CHARACTER":
            cid = pos[0].lower()
            c = {}
            preset = kv.pop("preset", None) or (pos[1] if len(pos) > 1 else None)
            if preset:
                c["use"] = preset
            outfit, hair, body = {}, {}, {}
            for k, v in kv.items():
                if k in ("top", "bottom", "dress", "outer", "shoes", "hat", "neck", "back", "held", "eyewear"):
                    outfit[k] = _item(v)
                elif k in ("glasses",):
                    outfit["eyewear"] = {"type": v if v not in ("1", "true") else "glasses"}
                elif k == "extras":
                    outfit["extras"] = [_item(x) for x in v.split(",")]
                elif k == "hair":
                    p = v.split(":")
                    hair = {"style": p[0], **({"color": p[1]} if len(p) > 1 else {})}
                elif k in ("build", "height", "thickness"):
                    body[k] = _num(v) if k != "build" else v
                elif k in ("name", "line", "skin", "scale"):
                    c[k] = _num(v) if k == "scale" else v
                elif k in ("voice",):
                    c.setdefault("voice", {})["gender"] = v
            if outfit:
                c["outfit"] = outfit
            if hair:
                c["hair"] = hair
            if body:
                c["body"] = body
            spec["characters"][cid] = c
        elif head == "WARDROBE":
            cid, wname = pos[0].lower(), pos[1].lower()
            ow = {}
            for k, v in kv.items():
                if k == "extras":
                    ow["extras"] = [_item(x) for x in v.split(",")]
                else:
                    ow[k] = _item(v)
            spec["characters"].setdefault(cid, {}).setdefault("wardrobe", {})[wname] = ow
        elif head == "VOICE":
            vid = pos[0].lower()
            v = {k: _num(val) for k, val in kv.items()}
            if len(pos) > 1:
                v["gender"] = pos[1]
            spec["voices"][vid] = v
        elif head == "SCENE":
            env = {"type": pos[0] if pos else "street"}
            sc = {"id": f"sc{len(spec['scenes']) + 1}", "environment": env, "shots": []}
            for k, v in kv.items():
                if k in ("time", "weather", "wall", "floor", "ground"):
                    env[k] = _num(v) if k == "ground" else v
                elif k == "music":
                    sc["music"] = {"mood": v}
                elif k == "ambience":
                    sc["ambience"] = v.split(",")
                elif k == "id":
                    sc["id"] = v
                elif k == "title":
                    sc["title"] = v
            spec["scenes"].append(sc)
            scene, shot = sc, None
        elif head == "SHOT":
            if scene is None:
                scene = {"id": "sc1", "environment": {"type": "street"}, "shots": []}
                spec["scenes"].append(scene)
            shot = {"id": f"s{sum(len(s['shots']) for s in spec['scenes']) + 1}", "cast": {}, "dialogue": [], "sfx": [], "fx": []}
            cam = {}
            for p in pos:
                m2 = re.match(r"^([\d.]+)s?$", p)
                if m2:
                    shot["duration"] = float(m2.group(1))
                elif p in ("wide", "full", "medium", "close", "extreme_close"):
                    cam["framing"] = p
            for k, v in kv.items():
                if k in ("camera", "move"):
                    cam["move"] = v
                elif k in ("target", "focus", "shake", "handheld", "framing"):
                    cam[k] = _num(v)
                elif k == "zoom":
                    cam["zoom"] = [_num(x) for x in v.split(",")] if "," in v else _num(v)
                elif k == "duration":
                    shot["duration"] = float(v)
                elif k == "id":
                    shot["id"] = v
                elif k in ("fade_in", "fade_out"):
                    shot[k] = float(v)
                elif k == "title":
                    shot["title"] = {"text": v}
                elif k == "sub":
                    shot.setdefault("title", {})["sub"] = v
            if cam:
                shot["camera"] = cam
            scene["shots"].append(shot)
        elif head == "SFX" and shot is not None:
            d = {"type": pos[0]} if pos else {}
            d.update({k: _num(v) for k, v in kv.items()})
            shot["sfx"].append(d)
        elif head == "FX" and shot is not None:
            d = {"type": pos[0]} if pos else {}
            d.update({k: _num(v) for k, v in kv.items()})
            shot["fx"].append(d)
        elif head == "NARRATOR" and shot is not None:
            shot["dialogue"].append({"speaker": "narrator", "text": " ".join(pos)})
        elif shot is not None:          # actor line:  mira at=0.2 does=walk to=0.6 emotion=sad
            cid = head.lower()
            c = shot["cast"].setdefault(cid, {})
            for k, v in kv.items():
                if k in ("does", "do", "action"):
                    continue
                if k in ("x", "depth", "scale"):
                    c[k] = _num(v)
                elif k in ("facing", "emotion", "look", "gesture", "wear", "held"):
                    c[k] = v
            do = kv.get("does") or kv.get("do") or kv.get("action") or (pos[0] if pos else None)
            if do:
                a = {"do": do, "at": _num(kv.get("at", 0))}
                for k in ("to", "dur", "speed", "emotion", "facing"):
                    if k in kv:
                        a[k] = _num(kv[k])
                c.setdefault("actions", []).append(a)
        else:
            raise ValueError(f"line {ln}: don't understand '{line[:60]}'. Expected TITLE/CHARACTER/VOICE/SCENE/SHOT or a character line.")
    return spec

def load(path_or_text: str) -> dict:
    p = path_or_text
    if os.path.exists(p):
        txt = open(p, encoding="utf-8").read()
        ext = os.path.splitext(p)[1].lower()
        if ext == ".json":
            return json.loads(txt)
        if ext in (".yaml", ".yml"):
            import yaml
            return yaml.safe_load(txt)
        if ext in (".stk", ".txt", ".md"):
            return parse_stk(txt)
        return json.loads(txt)
    t = path_or_text.strip()
    return json.loads(t) if t.startswith("{") else parse_stk(t)

# ---------------------------------------------------------------- normalise + lint
def _suggest(word, options):
    m = difflib.get_close_matches(str(word), options, n=3, cutoff=0.5)
    return f" Did you mean: {', '.join(m)}?" if m else ""

def normalize(spec: dict, project_dir=None):
    """Return (spec, issues). issues = list of dicts(level, where, msg)."""
    s = copy.deepcopy(spec)
    issues = []
    cat = CAT.build()
    def warn(where, msg, level="warning"):
        issues.append(dict(level=level, where=where, msg=msg))
    s.setdefault("title", "Untitled")
    s.setdefault("settings", {})
    s.setdefault("characters", {})
    s.setdefault("voices", {})
    st = s["settings"]
    st.setdefault("quality", "standard")
    st.setdefault("style", "cinema")
    if st["quality"] not in cat["quality"]:
        warn("settings.quality", f"unknown quality '{st['quality']}'." + _suggest(st["quality"], cat["quality"]))
        st["quality"] = "standard"
    # characters
    chars = {}
    for cid, c in s["characters"].items():
        cid = cid.lower()
        c = copy.deepcopy(c) if isinstance(c, dict) else {"use": c}
        base = None
        use = c.pop("use", None)
        if isinstance(spec.get("characters"), dict) and isinstance(c, dict) and not use and not c and cid in PRESETS:
            use = cid
        if use:
            base = load_named(use, project_dir)
            if base is None:
                warn(f"characters.{cid}", f"unknown preset '{use}'." + _suggest(use, list(PRESETS)), "error")
                base = PRESETS["stick"]
        chars[cid] = deep_merge(base or {}, c)
        if base is None and not c:
            chars[cid] = deep_merge(PRESETS["stick"], {"name": cid.title()})
        chars[cid].setdefault("name", cid.title())
    s["characters"] = chars
    vs = {}
    for vid in set(list(s["voices"]) + list(chars)):
        v = dict((chars.get(vid, {}).get("voice") or {}))
        v.update(s["voices"].get(vid, {}))
        v.setdefault("provider", st.get("voice_provider", "auto"))
        v.setdefault("language", st.get("language", "en"))
        vs[vid] = v
    vs.setdefault("narrator", dict(gender="male", provider=st.get("voice_provider", "auto"), language=st.get("language", "en"), rate=0.95))
    s["voices"] = vs
    # scenes / shots
    sid_seen = set()
    for si, sc in enumerate(s.get("scenes", [])):
        sc.setdefault("id", f"sc{si + 1}")
        env = sc.setdefault("environment", {"type": "street"})
        if isinstance(env, str):
            env = sc["environment"] = {"type": env}
        if env.get("type") not in cat["environments"]:
            warn(f"scenes[{si}].environment.type", f"unknown environment '{env.get('type')}'." + _suggest(env.get("type"), cat["environments"]), "error")
        if env.get("time") and env["time"] not in cat["times"]:
            warn(f"scenes[{si}].environment.time", f"unknown time '{env['time']}'." + _suggest(env["time"], cat["times"]))
        if env.get("weather") and env["weather"] not in cat["weather"]:
            warn(f"scenes[{si}].environment.weather", f"unknown weather '{env['weather']}'." + _suggest(env["weather"], cat["weather"]))
        mu = sc.get("music")
        if isinstance(mu, str):
            sc["music"] = {"mood": mu}
        if sc.get("music") and sc["music"].get("mood") not in cat["music_moods"]:
            warn(f"scenes[{si}].music", f"unknown mood '{sc['music'].get('mood')}'." + _suggest(sc["music"].get("mood"), cat["music_moods"]))
        for hi, sh in enumerate(sc.get("shots", [])):
            sh.setdefault("id", f"{sc['id']}_s{hi + 1}")
            if sh["id"] in sid_seen:
                sh["id"] = f"{sh['id']}_{hi}"
            sid_seen.add(sh["id"])
            sh.setdefault("cast", {})
            sh.setdefault("dialogue", [])
            where = f"shot {sh['id']}"
            for cid, cast in list(sh["cast"].items()):
                if cid.lower() != cid:
                    sh["cast"][cid.lower()] = sh["cast"].pop(cid)
                    cid = cid.lower()
                if cid not in chars:
                    warn(where, f"cast member '{cid}' is not defined in characters." + _suggest(cid, list(chars)), "error")
                if cast.get("action"):
                    cast.setdefault("actions", []).insert(0, {"do": cast.pop("action"), "at": 0, **({"to": cast.pop("to")} if "to" in cast else {})})
                for a in cast.get("actions", []):
                    if (a.get("do") or "idle") not in cat["actions"]:
                        warn(where, f"unknown action '{a.get('do')}' for {cid}." + _suggest(a.get("do"), cat["actions"]), "error")
                if cast.get("emotion") and cast["emotion"] not in cat["emotions"]:
                    warn(where, f"unknown emotion '{cast['emotion']}'." + _suggest(cast["emotion"], cat["emotions"]))
            for d in sh["dialogue"]:
                d["speaker"] = str(d.get("speaker", "narrator")).lower()
                if d["speaker"] != "narrator" and d["speaker"] not in chars:
                    warn(where, f"dialogue speaker '{d['speaker']}' not in characters." + _suggest(d["speaker"], list(chars)), "error")
                if not d.get("text"):
                    warn(where, "dialogue line without text", "error")
            for sf in sh.get("sfx", []):
                if sf.get("type") not in cat["sfx"] + ["footsteps"]:
                    warn(where, f"unknown sfx '{sf.get('type')}'." + _suggest(sf.get("type"), cat["sfx"]))
            for fx in sh.get("fx", []):
                if fx.get("type") not in cat["fx"]:
                    warn(where, f"unknown fx '{fx.get('type')}'." + _suggest(fx.get("type"), cat["fx"]))
            cam = sh.get("camera")
            if isinstance(cam, dict) and cam.get("move") and cam["move"] not in cat["camera_moves"]:
                warn(where, f"unknown camera move '{cam['move']}'." + _suggest(cam["move"], cat["camera_moves"]))
            if cam and isinstance(cam, dict) and cam.get("target") and cam["target"] not in sh["cast"] and not isinstance(cam["target"], list):
                warn(where, f"camera target '{cam['target']}' is not in this shot's cast.")
    if not s.get("scenes"):
        warn("scenes", "project has no scenes", "error")
    return s, issues
