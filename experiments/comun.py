"""Helper shared by the exp*.py launchers: runs a script of this folder as a subprocess."""
import os
import subprocess
import sys
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}


def lanzar(*args, out=None):
    """python experiments/<args...>  (stdout to `out` if given)."""
    t = time.time()
    print(">", " ".join(["python", *args]) + (f"  > {out}" if out else ""), flush=True)
    if out:
        with open(ROOT / out, "w", encoding="utf-8") as f:
            subprocess.run([PY, *args], cwd=ROOT, check=True, stdout=f, env=ENV)
    else:
        subprocess.run([PY, *args], cwd=ROOT, check=True, env=ENV, stdout=subprocess.DEVNULL)
    print(f"  ok ({time.time() - t:.0f} s)", flush=True)


def existe(*rel):
    return all((ROOT / r).exists() for r in rel)
