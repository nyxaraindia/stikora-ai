"""SRT / VTT writers."""
from __future__ import annotations

def _ts(t, vtt=False):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{'.' if vtt else ','}{ms:03d}"

def write_srt(cues, path, vtt=False):
    lines = ["WEBVTT", ""] if vtt else []
    for i, (t0, t1, text, who) in enumerate(cues, 1):
        if not vtt:
            lines.append(str(i))
        lines.append(f"{_ts(t0, vtt)} --> {_ts(t1, vtt)}")
        lines.append(text)
        lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
