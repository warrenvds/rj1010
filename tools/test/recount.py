"""Independent recount: each runner's km straight from Kobus's export by Strava athlete id, compared with the built page data.
Written separately from build_data.py on purpose. usage: recount.py <export.xlsx> <built.json>   exit 1 on any mismatch"""
import sys, json, datetime as dt, openpyxl
from collections import defaultdict
xlsx, js = sys.argv[1], sys.argv[2]
D = json.load(open(js)); N = D['through']; start = dt.date.fromisoformat(D['start'])
OK = {'run', 'trail run', 'walk', 'treadmill', 'hike', 'virtual run', 'treadmill workout'}
rows = list(openpyxl.load_workbook(xlsx, read_only=True)['Activities'].iter_rows(values_only=True)); h = rows[0]
seen, by_id = set(), defaultdict(float)
for r in rows[1:]:
    r = dict(zip(h, r)); aid = str(r.get('activity_id') or '').strip()
    if not aid or aid in seen: continue
    seen.add(aid)
    if aid in set(D.get('transfers', [])): continue   # credited to someone else via the manual sheet
    d = r['activity_date']; d = d.date() if hasattr(d, 'date') else dt.date.fromisoformat(str(d)[:10])
    day = (d - start).days + 1
    if str(r['activity_type']).strip().lower() in OK and 1 <= day <= N and 0 < float(r['distance_km'] or 0) <= 250:
        by_id[str(r['athlete_id']).strip()] += float(r['distance_km'])
page = defaultdict(float)
for a in D['acts']:
    if a[1] <= N: page[a[0]] += a[2]
extras = set(D.get('extras', {})); ids = D.get('strava', {}); bad = []; checked = 0; noid = []
for name, km in page.items():
    if name in extras: continue
    i = str(ids.get(name) or '').strip()
    if not i: noid.append(name); continue
    checked += 1
    exp = by_id.get(i, 0) + D.get('manual_km', {}).get(name, 0)   # plus hand entries from the manual sheet
    if abs(exp - km) > 0.05: bad.append(f"{name}: page {km:.2f} km, export + manual {exp:.2f} km")
print(f"recount: {checked} runners checked against the export by Strava id, {len(bad)} mismatches; page total {sum(page.values()):.1f} km through day {N}")
if noid: print("  no Strava id (manual entries, checked by hand):", ', '.join(noid))
for b in bad: print("  MISMATCH", b)
sys.exit(1 if bad else 0)
