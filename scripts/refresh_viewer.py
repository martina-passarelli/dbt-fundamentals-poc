import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
project = root / "project"
viewer = root / "viewer"
viewer.mkdir(exist_ok=True)

for name in ("poc.duckdb", "raw.duckdb"):
    src = project / name
    dst = viewer / name
    try:
        shutil.copy2(src, dst)
    except PermissionError:
        print(f"Impossibile copiare {name}: file in uso da un altro processo.")
        sys.exit(1)
    print(f"{src} -> {dst}")
