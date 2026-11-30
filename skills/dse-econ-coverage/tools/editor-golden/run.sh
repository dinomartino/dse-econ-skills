#!/bin/sh
# Re-export tests/fixtures/editor-golden.json from the worksheet editor.
#   tools/editor-golden/run.sh [editor checkout] [git ref]
# Defaults: $DSE_EDITOR, else DSE_ECON_Worksheet-editor beside this skill's folder or beside
# the repo (skills/<name>/), at origin/develop. Read-only on the editor: it
# exports the ref's sources with `git archive` into a temporary folder and runs the
# editor's coverage code there with the editor's node_modules (vitest).
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
if [ -n "${1:-}" ]; then EDITOR=$1
elif [ -n "${DSE_EDITOR:-}" ]; then EDITOR=$DSE_EDITOR
elif [ -d "$ROOT/../DSE_ECON_Worksheet-editor/.git" ]; then EDITOR=$ROOT/../DSE_ECON_Worksheet-editor
else EDITOR=$ROOT/../../../DSE_ECON_Worksheet-editor; fi
EDITOR=$(cd "$EDITOR" && pwd)
REF=${2:-origin/develop}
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
cd "$TMP"
GOLDEN_CASES="$ROOT/tests/fixtures/editor-cases.json" GOLDEN_OUT="$TMP/golden.json" \
  node node_modules/vitest/vitest.mjs run --config vitest.config.mjs --reporter dot >/dev/null
python3 - "$TMP/golden.json" "$ROOT/tests/fixtures/editor-golden.json" "$COMMIT" <<'PY'
import json, sys
g = json.load(open(sys.argv[1], encoding="utf-8"))
g = {"note": g.pop("note"), "editorCommit": sys.argv[3], **g}
open(sys.argv[2], "w", encoding="utf-8").write(json.dumps(g, ensure_ascii=False, indent=1) + "\n")
PY
echo "wrote tests/fixtures/editor-golden.json from the editor at $COMMIT"
