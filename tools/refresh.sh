#!/bin/bash
# Morning refresh in one go: build, check, publish to GitHub, print the morning pack.
# usage: tools/refresh.sh <export.xlsx> [extra build_data args]   (download the newest Kobus files first; see README)
set -e
cd "$(dirname "$0")/.."
X="$1"; shift
OUT=/tmp/rj-live.json
python3 tools/build_data.py "$X" 2026-12-01 "$OUT" "$@" > /tmp/rj-report.txt 2>&1 || { cat /tmp/rj-report.txt; exit 1; }
python3 tools/make_site.py "$OUT" index.html > /dev/null
node "${UX:-/home/claude/rj26/ux.js}" "$PWD/index.html" 2>&1 | tail -1 | tee /tmp/rj-ux.txt
grep -q "ISSUES none" /tmp/rj-ux.txt || { echo "UX check failed, not publishing"; exit 1; }
git add -A
git -c user.name="Warren van der Struys" -c user.email="warrenvds@users.noreply.github.com" commit -qm "${MSG:-Day} $(python3 -c "import json;print(json.load(open('$OUT'))['through'])") refresh

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01E4X9djz4jgCCquvU2urwao" || true
git -c push.negotiate=true push -q origin main
echo "=== REPORT"; cat /tmp/rj-report.txt
echo "=== PACK"; node "$(dirname "$0")/test/pack.js" "$PWD/index.html"
