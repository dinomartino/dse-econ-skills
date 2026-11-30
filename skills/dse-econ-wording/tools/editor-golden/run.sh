#!/bin/sh
# Re-export tests/fixtures/editor-golden.json from the Econ Worksheet editor.
#   DSE_EDITOR=/path/to/editor-checkout tools/editor-golden/run.sh [git ref]
# Without DSE_EDITOR: a DSE_ECON_Worksheet-editor folder beside this skill or beside the repo.
# Ref default: origin/develop. Read-only on the editor: it exports the ref's sources with
# `git archive` into a temporary folder and runs export.test.ts there with the editor's
# node_modules (vitest). Only results, data and hashes reach the golden file.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
if [ -z "${DSE_EDITOR:-}" ]; then
  for d in "$ROOT/../DSE_ECON_Worksheet-editor" "$ROOT/../../../DSE_ECON_Worksheet-editor"; do
    if [ -d "$d/.git" ]; then DSE_EDITOR=$d; break; fi
  done
fi
: "${DSE_EDITOR:?set DSE_EDITOR to the editor checkout}"
EDITOR=$(cd "$DSE_EDITOR" && pwd)
REF=${1:-origin/develop}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
git -C "$EDITOR" archive "$REF" src | tar -x -C "$TMP"
ln -s "$EDITOR/node_modules" "$TMP/node_modules"
cp "$HERE/export.test.ts" "$TMP/export.test.ts"
cat > "$TMP/vitest.config.mjs" <<CONF
import { fileURLToPath } from 'node:url';
export default { resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  test: { include: ['export.test.ts'], environment: 'node' } };
CONF
COMMIT=$(git -C "$EDITOR" rev-parse --short "$REF")
GLOSSARY=$(cd "$TMP" && ls src/glossary/data/*.json | head -1)
cd "$TMP"
GOLDEN_CASES="$ROOT/tests/fixtures/editor-cases.json" GOLDEN_FACTS="$ROOT/tests/fixtures/facts.json" \
GOLDEN_GLOSSARY="$TMP/$GLOSSARY" GOLDEN_OUT="$TMP/golden.json" \
  node node_modules/vitest/vitest.mjs run --config vitest.config.mjs --reporter dot >/dev/null
python3 - "$TMP" "$ROOT/tests/fixtures/editor-golden.json" "$COMMIT" "$GLOSSARY" <<'PY'
import hashlib, json, sys
from pathlib import Path
tmp, out, commit, glossary = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(0, str(Path(out).resolve().parent.parent))
from editor_sources import SOURCES  # tests/editor_sources.py: the editor files the skill follows
g = json.load(open(tmp / "golden.json", encoding="utf-8"))
sources = {p: hashlib.sha256((tmp / p).read_bytes()).hexdigest() for p in SOURCES}
g = {"note": g.pop("note"), "editorCommit": commit, "sources": sources, **g}
open(out, "w", encoding="utf-8").write(json.dumps(g, ensure_ascii=False, indent=1) + "\n")
PY
echo "wrote tests/fixtures/editor-golden.json from the editor at $COMMIT"
