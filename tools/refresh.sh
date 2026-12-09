#!/bin/bash
# Build, check and publish in one go, then print the morning pack.
# usage: tools/refresh.sh <export.xlsx> [extra build_data args]     MSG="what changed;" to label the commit, FORCE=1 to override the guard
# Download the newest Kobus files first (README: "Which Kobus files to use"). First time on a new machine: bash tools/test/setup.sh
set -eo pipefail
cd "$(dirname "$0")/.."
X="$1"; shift
OUT=/tmp/rj-live.json; T=tools/test
# collaborators (e.g. Rainer) also push to main: pick up their template changes before building, and stop if the histories have split
git fetch -q origin main && git merge -q --ff-only origin/main || { echo "GITHUB HAS CHANGES THAT DON'T FAST-FORWARD: merge them by hand first, nothing published"; exit 1; }
[ -d $T/node_modules ] || bash $T/setup.sh
if [ -n "$STATUS" ]; then   # Kobus's scrape_status.json: STATUS=<path> [FILE_ID=..] [REV=..]
  set +e; python3 tools/check_status.py "$STATUS" $FILE_ID $REV | tee /tmp/rj-status.txt; rc=${PIPESTATUS[0]}; set -e
  [ $rc = 0 ] || [ "$FORCE" = 1 ] || { echo "SCRAPE NOT VERIFIED (status check $rc): rebuild from the last verified export instead"; exit 1; }
fi
python3 tools/build_data.py "$X" 2026-12-01 "$OUT" "$@" > /tmp/rj-report.txt 2>&1 || { cat /tmp/rj-report.txt; echo "BUILD FAILED, nothing published"; exit 1; }
python3 $T/recount.py "$X" "$OUT" | tee /tmp/rj-recount.txt || { echo "RECOUNT MISMATCH, nothing published"; exit 1; }
python3 tools/guard.py "$OUT" data/2026/builds/latest.json | tee /tmp/rj-guard.txt || exit 1
python3 tools/make_site.py "$OUT" index.html > /dev/null
node $T/ux.js "$PWD/index.html" 2>&1 | tail -1 | tee /tmp/rj-ux.txt
grep -q "ISSUES none" /tmp/rj-ux.txt || { git checkout -- index.html; echo "PAGE CHECK FAILED, nothing published"; exit 1; }
node $T/sorttest.js "$PWD/index.html" 2>&1 | tail -8 | tee /tmp/rj-sort.txt
grep -q "SORT ISSUES none" /tmp/rj-sort.txt || { git checkout -- index.html; echo "TABLE CHECK FAILED, nothing published"; exit 1; }
N=$(python3 -c "import json;print(json.load(open('$OUT'))['through'])")
cp "$OUT" data/2026/builds/latest.json; cp "$OUT" data/2026/builds/day$N.json
git add -A
git -c user.name="Warren van der Struys" -c user.email="warrenvds@users.noreply.github.com" commit -qm "${MSG:-} Day $N refresh

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01E4X9djz4jgCCquvU2urwao" || true
git -c push.negotiate=true push -q origin main
[ -s data/2026/pending_manual.csv ] && { echo "=== MANUAL ROWS TO ADD (once the adult's activity is in the export)"; tail -n +2 data/2026/pending_manual.csv; }
echo "=== NAMES TO CHECK"; grep "NAME CHECK" /tmp/rj-report.txt || echo "  none"
echo "=== REPORT"; grep -v "NAME CHECK\|has no activities yet\|has no km yet" /tmp/rj-report.txt
echo "=== PACK"; node $T/pack.js "$PWD/index.html"
