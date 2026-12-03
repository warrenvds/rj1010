"""Check Kobus's scrape_status.json (Production) before a build. usage: check_status.py <scrape_status.json> [workbook_file_id] [workbook_revision]
Accepts only status 'complete' for today's 03:00 SAST window, with the workbook id/revision matching live_file_id/live_revision.
Exit 0 = build from the new scrape; 2 = partial (keep the last verified build, report profiles_not_covered); 1 = missing, stale or mismatched."""
import sys, json, datetime as dt
from zoneinfo import ZoneInfo
try: S = json.load(open(sys.argv[1]))
except Exception as e: print(f"status: cannot read scrape_status.json ({e})"); sys.exit(1)
today = dt.datetime.now(ZoneInfo('Africa/Johannesburg')).date().isoformat()
st = str(S.get('status', '')).lower(); window = json.dumps({k: v for k, v in S.items() if 'window' in k.lower() or 'run' in k.lower()})
print(f"status: {st or '?'} | window {window} | not covered: {S.get('profiles_not_covered', '?')} | report: {S.get('coverage_report_url', '-')}")
problems = []
if today not in window: problems.append(f"window doesn't mention today ({today}): stale status?")
if len(sys.argv) > 2 and str(S.get('live_file_id', '')) and sys.argv[2] != str(S.get('live_file_id')): problems.append(f"workbook id {sys.argv[2]} != live_file_id {S.get('live_file_id')}")
if len(sys.argv) > 3 and str(S.get('live_revision', '')) and sys.argv[3] != str(S.get('live_revision')): problems.append(f"workbook revision {sys.argv[3]} != live_revision {S.get('live_revision')}")
for p in problems: print("  STATUS", p)
if problems: sys.exit(1)
if st == 'partial': print("  STATUS partial scrape: keep the last verified build; manual changes can still be rebuilt against it"); sys.exit(2)
if st != 'complete': print(f"  STATUS unexpected status '{st}'"); sys.exit(1)
print("status: complete, OK to build")
