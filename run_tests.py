"""Run both applications in separate processes so imports cannot collide."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
failed = False
for folder in (root, root / "historical" / "v2"):
    print(f"Testing {folder.name}", flush=True)
    result = subprocess.run([sys.executable, "-E", "-m", "unittest", "discover"], cwd=folder)
    failed |= result.returncode != 0
sys.exit(int(failed))
