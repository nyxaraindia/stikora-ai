#!/usr/bin/env python3
"""Launcher: runs the STIKORA CLI from the skill folder on any OS, no PATH or install needed.
   python scripts/stikora.py setup [--voices]   -> creates .venv and installs dependencies
   python scripts/stikora.py <command> ...      -> see `python scripts/stikora.py --help`"""
import os, sys, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = os.path.join(ROOT, ".venv")
VPY = os.path.join(VENV, "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")

def setup(argv):
    py = sys.executable
    if not os.path.exists(VPY):
        print("creating virtual environment ...", flush=True)
        subprocess.check_call([py, "-m", "venv", VENV])
    pkgs = ["pillow", "numpy", "imageio-ffmpeg"]
    if "--voices" in argv:
        pkgs.append("edge-tts")
    print("installing:", " ".join(pkgs), flush=True)
    subprocess.check_call([VPY, "-m", "pip", "install", "--upgrade", "pip", "-q"])
    subprocess.check_call([VPY, "-m", "pip", "install", "-q"] + pkgs)
    print("setup complete. Now run: python scripts/stikora.py doctor")
    return 0

def main():
    argv = sys.argv[1:]
    if argv and argv[0] == "setup":
        return setup(argv[1:])
    if os.path.exists(VPY) and os.path.abspath(sys.executable) != os.path.abspath(VPY) and not os.environ.get("STIKORA_NO_VENV"):
        return subprocess.call([VPY, os.path.abspath(__file__)] + argv)
    sys.path.insert(0, ROOT)
    try:
        import PIL, numpy  # noqa
    except ImportError:
        print("Missing dependencies. Run:  python scripts/stikora.py setup   (or: pip install pillow numpy imageio-ffmpeg)")
        return 2
    from stikora.cli import main as cli_main
    return cli_main(argv)

if __name__ == "__main__":
    sys.exit(main())
