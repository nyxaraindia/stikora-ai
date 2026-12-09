"""Voice generation with a graceful provider chain. Works with zero installs (blip voice) and
upgrades automatically to real speech when edge-tts, pyttsx3, espeak-ng, macOS say, piper or a custom command exists."""
from __future__ import annotations
import os, re, sys, shutil, subprocess, tempfile, asyncio, math
import numpy as np
from . import audio as A
from .util import stable_hash, seeded

EDGE_VOICES = {   # (language prefix, gender) -> neural voice id. Verify with: stikora voices
    ("en", "female"): "en-US-AriaNeural", ("en", "male"): "en-US-GuyNeural", ("en", "child"): "en-US-AnaNeural",
    ("en-gb", "female"): "en-GB-SoniaNeural", ("en-gb", "male"): "en-GB-RyanNeural",
    ("en-in", "female"): "en-IN-NeerjaNeural", ("en-in", "male"): "en-IN-PrabhatNeural",
    ("hi", "female"): "hi-IN-SwaraNeural", ("hi", "male"): "hi-IN-MadhurNeural",
    ("ml", "female"): "ml-IN-SobhanaNeural", ("ml", "male"): "ml-IN-MidhunNeural",
    ("ta", "female"): "ta-IN-PallaviNeural", ("ta", "male"): "ta-IN-ValluvarNeural",
    ("te", "female"): "te-IN-ShrutiNeural", ("te", "male"): "te-IN-MohanNeural",
    ("kn", "female"): "kn-IN-SapnaNeural", ("kn", "male"): "kn-IN-GaganNeural",
    ("bn", "female"): "bn-IN-TanishaaNeural", ("bn", "male"): "bn-IN-BashkarNeural",
    ("es", "female"): "es-ES-ElviraNeural", ("es", "male"): "es-ES-AlvaroNeural",
    ("fr", "female"): "fr-FR-DeniseNeural", ("fr", "male"): "fr-FR-HenriNeural",
    ("de", "female"): "de-DE-KatjaNeural", ("de", "male"): "de-DE-ConradNeural",
    ("it", "female"): "it-IT-ElsaNeural", ("it", "male"): "it-IT-DiegoNeural",
    ("pt", "female"): "pt-BR-FranciscaNeural", ("pt", "male"): "pt-BR-AntonioNeural",
    ("ja", "female"): "ja-JP-NanamiNeural", ("ja", "male"): "ja-JP-KeitaNeural",
    ("ko", "female"): "ko-KR-SunHiNeural", ("ko", "male"): "ko-KR-InJoonNeural",
    ("zh", "female"): "zh-CN-XiaoxiaoNeural", ("zh", "male"): "zh-CN-YunxiNeural",
    ("ar", "female"): "ar-SA-ZariyahNeural", ("ar", "male"): "ar-SA-HamedNeural",
    ("ru", "female"): "ru-RU-SvetlanaNeural", ("ru", "male"): "ru-RU-DmitryNeural",
    ("id", "female"): "id-ID-GadisNeural", ("id", "male"): "id-ID-ArdiNeural",
    ("tr", "female"): "tr-TR-EmelNeural", ("tr", "male"): "tr-TR-AhmetNeural",
    ("ur", "female"): "ur-PK-UzmaNeural", ("ur", "male"): "ur-PK-AsadNeural",
}

def ffmpeg_exe():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None

def to_wav(src, dst, sr=A.SR):
    ff = ffmpeg_exe()
    if not ff:
        raise RuntimeError("ffmpeg not found (needed to convert audio). Install ffmpeg or `pip install imageio-ffmpeg`.")
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", str(sr), "-c:a", "pcm_s16le", dst], check=True)

def have(mod):
    try:
        __import__(mod)
        return True
    except Exception:
        return False

def available() -> dict:
    return {
        "edge-tts": have("edge_tts"), "pyttsx3": have("pyttsx3"), "espeak-ng": bool(shutil.which("espeak-ng") or shutil.which("espeak")),
        "say(macOS)": bool(shutil.which("say")), "piper": bool(shutil.which("piper")), "blip(builtin)": True,
    }

# ------------------------------------------------------------------ providers
def _lang_key(lang, gender):
    lang = (lang or "en").lower()
    for k in (lang, lang.split("-")[0]):
        if (k, gender) in EDGE_VOICES:
            return EDGE_VOICES[(k, gender)]
    return EDGE_VOICES.get((lang.split("-")[0], "female"), "en-US-AriaNeural")

def _pct(v):
    return f"{int(round((float(v) - 1.0) * 100)):+d}%"

def synth_edge(text, v, out):
    import edge_tts
    gender = v.get("gender", "female")
    voice = v.get("voice") or _lang_key(v.get("language", "en"), "female" if gender == "neutral" else gender)
    pitch = int(v.get("pitch", 0))
    kw = dict(rate=_pct(v.get("rate", 1.0)), pitch=f"{pitch:+d}Hz", volume=f"{int((float(v.get('volume', 1.0)) - 1) * 100):+d}%")
    mp3 = out + ".mp3"
    async def go():
        await edge_tts.Communicate(text, voice, **kw).save(mp3)
    try:
        asyncio.run(go())
    except RuntimeError:
        loop = asyncio.new_event_loop()
        loop.run_until_complete(go())
        loop.close()
    to_wav(mp3, out)
    os.remove(mp3)

def synth_pyttsx3(text, v, out):
    code = (
        "import sys,pyttsx3\n"
        "e=pyttsx3.init()\n"
        "g=sys.argv[3]; vs=e.getProperty('voices'); pick=None\n"
        "want=sys.argv[4].lower()\n"
        "for x in vs:\n"
        "    n=(x.name+' '+str(x.id)).lower()\n"
        "    if want and want in n: pick=x.id;break\n"
        "    if g=='female' and any(k in n for k in ('zira','female','hazel','susan','samantha','aria')): pick=pick or x.id\n"
        "    if g=='male' and any(k in n for k in ('david','mark','male','george','alex','guy')): pick=pick or x.id\n"
        "if pick: e.setProperty('voice',pick)\n"
        "e.setProperty('rate',int(175*float(sys.argv[5])))\n"
        "e.save_to_file(sys.argv[1],sys.argv[2]); e.runAndWait()\n"
    )
    raw = out + ".raw.wav"
    subprocess.run([sys.executable, "-c", code, text, raw, v.get("gender", "neutral"), str(v.get("voice") or ""), str(v.get("rate", 1.0))], check=True, timeout=120)
    to_wav(raw, out)
    os.remove(raw)

def synth_espeak(text, v, out):
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    lang = (v.get("language") or "en").split("-")[0]
    variant = v.get("variant") or {"female": "f3", "male": "m3", "child": "f5", "neutral": "m1"}.get(v.get("gender", "neutral"), "m1")
    voice = v.get("voice") or f"{lang}+{variant}"
    pitch = int(50 + float(v.get("pitch", 0)) * 0.5)
    cmd = [exe, "-v", voice, "-s", str(int(165 * float(v.get("rate", 1.0)))), "-p", str(max(0, min(99, pitch))), "-w", out, text]
    subprocess.run(cmd, check=True, timeout=120)

def synth_say(text, v, out):
    aiff = out + ".aiff"
    cmd = ["say", "-o", aiff, "-r", str(int(180 * float(v.get("rate", 1.0))))]
    if v.get("voice"):
        cmd += ["-v", v["voice"]]
    subprocess.run(cmd + [text], check=True, timeout=120)
    to_wav(aiff, out)
    os.remove(aiff)

def synth_piper(text, v, out):
    model = v.get("model") or os.environ.get("STIKORA_PIPER_MODEL")
    if not model:
        raise RuntimeError("piper needs voice.model=<path.onnx> or STIKORA_PIPER_MODEL")
    subprocess.run(["piper", "--model", model, "--output_file", out], input=text.encode("utf-8"), check=True, timeout=180)

def synth_command(text, v, out):
    tpl = v.get("command") or os.environ.get("STIKORA_TTS_COMMAND")
    if not tpl:
        raise RuntimeError("provider=command needs voice.command like: my-tts --text {text} --out {out}")
    import shlex
    parts = [p.format(text=text, out=out, voice=v.get("voice", ""), lang=v.get("language", "en")) for p in shlex.split(tpl)]
    subprocess.run(parts, check=True, timeout=300)

# ---- always-available blip voice ------------------------------------------------
VOWELS = {"a": (800, 1200), "e": (500, 1900), "i": (300, 2300), "o": (500, 900), "u": (350, 800), "y": (400, 2000)}

def synth_blip(text, v, out, sr=A.SR):
    """Syllable blips (retro dialogue voice). Pitch/rate per character; punctuation shapes the contour."""
    base = float(v.get("blip_pitch", 0)) or {"female": 330, "male": 150, "child": 420, "neutral": 230}.get(v.get("gender", "neutral"), 230)
    base *= 2 ** (float(v.get("pitch", 0)) / 120.0)
    rate = float(v.get("rate", 1.0))
    rng = seeded("blip", text, v.get("gender"), base)
    chunks, gap = [], 0.0
    words = re.findall(r"[\w']+|[.,!?;:]", text)
    for wd in words:
        if wd in ".!?;:":
            chunks.append(np.zeros(int(0.30 / rate * sr), np.float32))
            continue
        if wd == ",":
            chunks.append(np.zeros(int(0.16 / rate * sr), np.float32))
            continue
        sylls = max(1, len(re.findall(r"[aeiouy]+", wd.lower())))
        for s_i in range(sylls):
            vow = next((c for c in wd.lower() if c in VOWELS), "a")
            f1, f2 = VOWELS[vow]
            dur = (0.075 + 0.04 * rng.random()) / rate
            n = int(dur * sr)
            t = np.arange(n, dtype=np.float32) / sr
            f0 = base * (1 + 0.28 * (rng.random() - 0.4)) * (1 + 0.1 * (1 if text.strip().endswith("?") and wd == words[-2 if len(words) > 1 else -1] else 0))
            ph = np.cumsum(2 * np.pi * (f0 * (1 + 0.06 * np.sin(2 * np.pi * 5 * t))) / sr)
            saw = sum(np.sin(ph * k) / k for k in range(1, 12))
            sig = A.filt(saw.astype(np.float32), f1 * 0.4, f2 * 1.5, sr) * 0.9
            sig += A.filt(saw.astype(np.float32), f1 * 0.7, f1 * 1.3, sr) * 0.8
            sig *= A.adsr(n, 0.008, 0.02, 0.75, 0.03, sr)
            chunks.append(sig.astype(np.float32))
            chunks.append(np.zeros(int(0.025 / rate * sr), np.float32))
        chunks.append(np.zeros(int(0.06 / rate * sr), np.float32))
    x = np.concatenate(chunks) if chunks else np.zeros(int(0.3 * sr), np.float32)
    x = A.norm(x, 0.7)
    A.write_wav(out, x, sr)

PROVIDERS = {"edge": synth_edge, "pyttsx3": synth_pyttsx3, "espeak": synth_espeak, "say": synth_say, "piper": synth_piper, "command": synth_command, "blip": synth_blip}

def _chain(v):
    p = (v.get("provider") or "auto").lower()
    if p != "auto":
        return [p] + ["blip"]
    order = []
    if have("edge_tts"):
        order.append("edge")
    if shutil.which("piper") and (v.get("model") or os.environ.get("STIKORA_PIPER_MODEL")):
        order.append("piper")
    if os.environ.get("STIKORA_TTS_COMMAND"):
        order.append("command")
    if sys.platform == "darwin" and shutil.which("say"):
        order.append("say")
    if shutil.which("espeak-ng") or shutil.which("espeak"):
        order.append("espeak")
    if have("pyttsx3"):
        order.append("pyttsx3")
    order.append("blip")
    return order

def apply_pitch(path, semis):
    if not semis:
        return
    x, sr = A.read_wav(path)
    f = 2 ** (semis / 12.0)
    y = A.resample(x, int(sr * f), sr) if False else np.interp(np.linspace(0, len(x) - 1, int(len(x) / f)), np.arange(len(x)), x).astype(np.float32)
    A.write_wav(path, y, sr)

def synthesize(text: str, voice: dict, cache_dir: str, log=None) -> dict:
    """Return dict(path, duration, provider). Cached by content hash."""
    os.makedirs(cache_dir, exist_ok=True)
    v = dict(voice or {})
    if v.get("file") and os.path.exists(v["file"]):
        out = os.path.join(cache_dir, f"file_{stable_hash([v['file'], os.path.getmtime(v['file'])])}.wav")
        if not os.path.exists(out):
            to_wav(v["file"], out)
        x, sr = A.read_wav(out)
        return dict(path=out, duration=len(x) / sr, provider="file")
    key = stable_hash([text, {k: v[k] for k in sorted(v) if k not in ("file",)}])
    out = os.path.join(cache_dir, f"v_{key}.wav")
    meta = out + ".provider"
    if os.path.exists(out):
        x, sr = A.read_wav(out)
        prov = open(meta).read() if os.path.exists(meta) else "cache"
        return dict(path=out, duration=len(x) / sr, provider=prov)
    last = None
    for prov in _chain(v):
        try:
            tmp = out + ".tmp.wav"
            PROVIDERS[prov](text, v, tmp)
            if prov in ("pyttsx3", "espeak", "say", "piper") and v.get("pitch_semitones"):
                apply_pitch(tmp, float(v["pitch_semitones"]))
            os.replace(tmp, out)
            open(meta, "w").write(prov)
            x, sr = A.read_wav(out)
            return dict(path=out, duration=len(x) / sr, provider=prov)
        except Exception as e:      # fall through to next provider
            last = e
            if log:
                log(f"voice provider '{prov}' failed ({type(e).__name__}: {e}); trying next")
    raise RuntimeError(f"all voice providers failed: {last}")

def estimate_duration(text, rate=1.0, wpm=150):
    words = max(1, len(text.split()))
    return words / (wpm * rate) * 60.0 + 0.25 * len(re.findall(r"[.!?]", text))
