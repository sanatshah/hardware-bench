#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
git submodule update --init Cores-VeeR-EH1

PIN="$(python3 - <<'PY'
import json
from pathlib import Path
pin = json.loads(Path("veer-core.pin.json").read_text())
print(pin["ref"])
PY
)"

ACTUAL="$(git -C Cores-VeeR-EH1 rev-parse HEAD)"
if [[ "$ACTUAL" != "$PIN" ]]; then
  echo "Submodule at $ACTUAL, expected $PIN" >&2
  echo "Run: git -C Cores-VeeR-EH1 checkout $PIN" >&2
  exit 1
fi

echo "VeeR core synced at ${PIN:0:12}"
