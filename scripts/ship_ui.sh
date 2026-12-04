#!/usr/bin/env bash
# ULTRON ship gate (batch E2) — one command before ANY UI change ships.
# Kills the manual prebuilt-regen trap forever: backend tests, frontend tests,
# build, prebuilt regen and the Playwright UI guard all run in order.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "=== [1/5] backend pytest ==="
.venv/bin/python -m pytest -q

echo "=== [2/5] frontend vitest ==="
(cd frontend && npx vitest run)

echo "=== [3/5] frontend build ==="
(cd frontend && npm run build)

echo "=== [4/5] prebuilt regen ==="
.venv/bin/python - <<'PYEOF'
import json, pathlib, shutil, sys
sys.path.insert(0, ".")
from launcher import ServiceLauncher
dist, pre = pathlib.Path("frontend/dist"), pathlib.Path("frontend/prebuilt")
for item in pre.iterdir():
    (shutil.rmtree(item) if item.is_dir() else item.unlink())
files = []
for src in dist.rglob("*"):
    if src.is_file():
        rel = src.relative_to(dist)
        (pre / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, pre / rel)
        if rel.name != "build-meta.json":
            files.append(rel.as_posix())
digest = ServiceLauncher._frontend_digest(pathlib.Path("frontend"))
(pre / "build-meta.json").write_text(json.dumps(
    {"api_url": "http://127.0.0.1:8000", "source_digest": digest, "files": sorted(files)}, indent=1))
print(f"prebuilt: {len(files)} files, digest {digest[:12]}")
PYEOF

echo "=== [5/5] Playwright UI guard ==="
.venv/bin/python scripts/ui_guard.py

echo "SHIP GATE: ALL GREEN"
