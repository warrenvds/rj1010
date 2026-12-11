"""Build the dashboard data for one refresh.

  python3 build_data.py <export.xlsx|2025> <start YYYY-MM-DD> <out.json> [--through N] [--final] [--side DIR]

<export.xlsx>  Kobus's Strava export (sheet "Activities"). "2025" replays last year's results.
--through N    last complete day to show. Default: yesterday, counted from today's date (07:00 refresh).
--final        results are locked (after 07:00 on Saturday 12 December).
--side DIR     folder with the hand-kept files below. Default: ../data/<year> next to this script.
                 wagers.csv      no,wager,payer,amount   (payer = participant name as on Strava)
                 payments.csv    date,name,amount,method,note (one row per payment, as received; repeats add up)
                 crews.csv       name,crew               (overrides the surname crews)
                 attendance.csv  day,name                (hosted-run attendance from the hosts)
                 extras.csv      name,kind,owner,day,km  (kids and pets without Strava; kind = kid or pet)
                 participants.csv name                   (sign people up by hand, e.g. they never rename their runs)
Sign-up: a club member is in once any activity in the 10 days is named like "RJ 10/10 Challenge - Day n";
then all their runs and walks in the 10 days count. Others are left out and listed in the report to nudge.
Prints a report of anything skipped or unmatched so it can be checked before publishing.
"""
import sys, os, csv, json, re, argparse, datetime as dt
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
p = argparse.ArgumentParser()
p.add_argument('src'); p.add_argument('start'); p.add_argument('out')
p.add_argument('--through', type=int); p.add_argument('--final', action='store_true'); p.add_argument('--side')
p.add_argument('--target', type=int, default=100000); p.add_argument('--today')
p.add_argument('--everyone', action='store_true', help='count every club member, not only those who signed up by naming a run')
A = p.parse_args()
start = dt.date.fromisoformat(A.start)
today = dt.date.fromisoformat(A.today) if A.today else dt.date.today()
base = json.load(open(os.path.join(HERE, 'data2025.json')))
TYPES = {'run': 'Run', 'trail run': 'Trail Run', 'treadmill': 'Treadmill', 'treadmill workout': 'Treadmill',
         'virtual run': 'Treadmill', 'walk': 'Walk', 'hike': 'Walk'}
report = []
TRANSFER = set()
SCRAPED = set()   # activity ids in the export, so a manual stand-in is dropped once the scraper catches up

def tidy(name):
    """Collapse spaces; fix words typed in ALL CAPS or all lower case (keeps 'van der', 'de')."""
    name = re.sub('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]', '', str(name or ''))   # flags and emoji in Strava names
    words = re.sub(r'\s+', ' ', name).strip().split(' ')
    keep = {'van', 'der', 'de', 'du', 'le', 'la', 'von', 'da', 'dos'}
    out = []
    for i, w in enumerate(words):
        if (w.isupper() and len(w) > 1) or w.islower():
            w = w.lower() if (i and w.lower() in keep) else '-'.join(x[:1].upper() + x[1:].lower() for x in w.split('-'))
        out.append(w)
    n = ' '.join(out)
    return ALIAS.get(n.lower(), n)

ALIAS = {}   # Strava name -> the name used in past years (aliases.csv), so history, profiles and first-timer tags line up
def load_aliases(folder):
    f = os.path.join(folder, 'aliases.csv')
    if not os.path.exists(f): f = os.path.join(HERE, '..', 'data', '2026', 'aliases.csv')
    if os.path.exists(f):
        with open(f, newline='', encoding='utf-8-sig') as fh:
            for r in csv.DictReader(fh):
                if r.get('strava_name') and r.get('name'): ALIAS[re.sub(r'\s+', ' ', r['strava_name']).strip().lower()] = r['name'].strip()

def num(x):
    try: return float(str(x).replace('R', '').replace(',', '').strip())
    except (TypeError, ValueError): return None

def read(name):
    f = os.path.join(side, name)
    if not os.path.exists(f): return []
    with open(f, newline='', encoding='utf-8-sig') as fh: return [{k.strip().lower(): (v or '').strip() for k, v in r.items() if k} for r in csv.DictReader(fh)]

if A.src == '2025':
    year = 2025
    acts = [[a, d, k, 'Run', None, None, None] for a, d, k in base['runs']]
    wagers = [w for w in base['wagers'] if w['payer'] != 'All participants']
    payments = {}
    for r in csv.DictReader(open(os.path.join(HERE, 'participants_2025.csv'))) if os.path.exists(os.path.join(HERE, 'participants_2025.csv')) else []:
        if num(r.get('paid')): payments['Others' if r['athlete'].lower().startswith('other') else r['athlete']] = num(r['paid'])
    D = dict(base, acts=acts, year=2025, start='2026-12-01', window='Tuesday 1 to Thursday 10 December',
             through=10, final=True, preview=True, wagers=wagers, payments=payments, crews={}, attendance={},
             note='Preview: these are the 2025 results replayed so you can see how the 2026 page will work. '
                  'Live 2026 results start on the morning of Wednesday 2 December, after Day 1.')
    side = A.side or os.path.join(HERE, '..', 'data', '2025')
    hs26 = os.path.join(HERE, '..', 'data', '2026', 'hosts.csv')
    if os.path.exists(hs26):
        with open(hs26, newline='', encoding='utf-8-sig') as fh: _h = list(csv.DictReader(fh))
        if len(_h) != 10 or any(None in r for r in _h): sys.exit('hosts.csv is damaged: it needs 10 rows with the same columns (a comma inside a value must be in quotes)')
        D['hosts'] = [{k: (v or 'TBC') if k in ('meeting_point', 'route', 'treats') else (v or '') for k, v in r.items()} for r in _h]
else:
    import openpyxl
    year = start.year
    side = A.side or os.path.join(HERE, '..', 'data', str(year))
    load_aliases(side)
    # manual-sheet rows marked "credit transfer": the Strava activity was someone else's run (Finn on Lezanne's watch), so it leaves the watch owner's total
    DAYFIX = {(r.get('activity_id') or '').strip(): dt.date.fromisoformat(r['date'].strip()) for r in read('day_overrides.csv') if (r.get('activity_id') or '').strip() and (r.get('date') or '').strip()}
    TRANSFER = {(r.get('source_activity_id') or '').strip() for r in read('manual_entries.csv') if 'credit transfer' in (r.get('data_notes') or '').lower() and (r.get('source_activity_id') or '').strip()}

    ws = openpyxl.load_workbook(A.src, data_only=True)['Activities']
    rows = list(ws.iter_rows(values_only=True)); h = [str(c).strip() if c else c for c in rows[0]]
    need = {'athlete_name', 'activity_date', 'activity_type', 'distance_km', 'activity_id'}
    if need - set(h): sys.exit(f'Export is missing columns: {sorted(need - set(h))}')
    seen, raw, skip = set(), [], Counter()
    SIGNUP = re.compile(r'\brj|retro', re.I)   # "RJ" (RJ, RJAC, RJ10/10) or "Retro" anywhere in the name or description, once, opts you in
    signed = set()
    for r in rows[1:]:
        r = dict(zip(h, r))
        aid = str(r.get('activity_id') or '').strip()
        SCRAPED.add(aid)
        if not aid: skip['no activity id'] += 1; continue
        if aid in seen: skip['duplicate activity'] += 1; continue
        if aid in TRANSFER: skip['credited to someone else (manual sheet)'] += 1; continue
        seen.add(aid)
        d = r['activity_date']
        try: d = d.date() if hasattr(d, 'date') else dt.date.fromisoformat(str(d)[:10])
        except ValueError: skip['unreadable date'] += 1; continue
        if aid in DAYFIX: d = DAYFIX[aid]   # day_overrides.csv: organiser's correction to the day an activity counts on
        day = (d - start).days + 1
        typ = TYPES.get(str(r['activity_type'] or '').strip().lower())
        km = num(r['distance_km'])
        if not typ: skip[f"type {r['activity_type']}"] += 1; continue
        if not 1 <= day <= 10: skip['outside the 10 challenge days'] += 1; continue
        if not km or km <= 0: skip['zero distance'] += 1; continue
        if km > 250: skip['over 250 km (check)'] += 1; report.append(f"  check: {r['athlete_name']} {km} km on day {day}"); continue
        el, mv, ela = (r.get(k) for k in ('elevation_gain_m', 'moving_time_s', 'elapsed_time_s'))
        if mv not in (None, '') and typ != 'Walk':   # counted, but flagged for a human look
            pace = int(mv) / 60 / km
            idle = ela not in (None, '') and int(ela) > 0 and int(mv) / int(ela) < 0.3
            if pace < 2.5 or pace > 20 or idle: report.append(f"  check: {r['athlete_name']} day {day}, {km} km {typ} at {pace:.1f} min/km ('{r.get('activity_name') or ''}')")
        if SIGNUP.search(' '.join(str(r.get(k) or '') for k in ('activity_name', 'activity_description', 'description'))): signed.add(str(r.get('athlete_id') or '').strip() or tidy(r['athlete_name']))
        raw.append((str(r.get('athlete_id') or '').strip(), tidy(r['athlete_name']), day, round(km, 2), typ,
                    None if el in (None, '') else float(el), None if mv in (None, '') else int(mv),
                    None if ela in (None, '') else int(ela)))
    # one name per athlete_id: the most common spelling (a renamed Strava profile stays one person)
    names = defaultdict(Counter)
    for r in raw:
        if r[0]: names[r[0]][r[1]] += 1
    canon = {i: c.most_common(1)[0][0] for i, c in names.items()}
    for i, c in names.items():
        if len(c) > 1: report.append(f"  merged names for athlete {i}: {', '.join(c)} -> {canon[i]}")
    dupe = defaultdict(set)
    for i, n in canon.items(): dupe[n].add(i)
    for n, ids in dupe.items():   # different people with the same name stay separate: "Sam Lee", "Sam Lee (2)"
        if len(ids) > 1:
            for k, i in enumerate(sorted(ids)[1:], 2): canon[i] = f'{n} ({k})'
            report.append(f"  two Strava accounts share the name {n}: {sorted(ids)}; shown as {n}, {n} (2). Ask them to add an initial on Strava")
    acts = [[canon.get(r[0], r[1]), *r[2:]] for r in raw]
    if not A.everyone:
        names_in = {canon.get(k, k) for k in signed} | {tidy(r.get('name')) for r in read('participants.csv') if r.get('name')}
        names_in |= {tidy(r.get('name')) for r in read('attendance.csv') if r.get('name')}   # turning up at a hosted run counts as signing up
        out = defaultdict(float)
        for a in acts:
            if a[0] not in names_in and a[1] <= max(1, (A.through if A.through is not None else (today - start).days)): out[a[0]] += a[2]
        acts = [a for a in acts if a[0] in names_in]
        report.append(f"signed up: {len({a[0] for a in acts})} people (named a run, or in participants.csv)")
        if out: report.append(f"  not signed up but ran in the challenge days ({len(out)}; nudge them to name a run, or add to participants.csv): " + ', '.join(f'{n} {k:.1f} km' for n, k in sorted(out.items(), key=lambda x: -x[1])))
    export_ids = {n: i for i, n in canon.items() if i.isdigit()}
    if skip: report.append('skipped: ' + ', '.join(f'{v} {k}' for k, v in skip.most_common()))
    D = dict(base, acts=acts, year=year, start=start.isoformat(), parts=[], alltime={},
             window=f"{start:%A %-d} to {start + dt.timedelta(days=9):%A %-d %B}", note='')

# Kobus's Profile Coverage tab: visible_unreadable_count > 0 = Strava showed activities we couldn't read (lower bound on a partial feed)
try:
    wb_cov = openpyxl.load_workbook(A.src, read_only=True) if A.src != '2025' else None
    if wb_cov and 'Profile Coverage' in wb_cov.sheetnames:
        cr = list(wb_cov['Profile Coverage'].iter_rows(values_only=True)); ch = [str(c or '').strip().lower() for c in cr[0]]
        if 'visible_unreadable_count' in ch:
            ni = next((i for i, c in enumerate(ch) if 'name' in c), 0); ui = ch.index('visible_unreadable_count')
            hid = [(tidy(r[ni]), r[ui]) for r in cr[1:] if r[ui] not in (None, '') and float(r[ui] or 0) > 0]
            if hid: report.append(f"  hidden activities seen but unreadable ({len(hid)}): " + ', '.join(f"{n} {int(float(c))}" for n, c in hid))
except Exception as e: report.append(f"  Profile Coverage tab not read ({e})")
# hand-kept side files
RULES = {'fixed', 'per_km', 'per_count', 'per_attendee', 'per_new_finisher', 'if_100', 'if_ahead_alltime', 'if_yes', 'per_day_beat', 'per_km_over', 'per_km_over_total', 'per_day_run', 'per_hosted', 'if_total', 'crew_rank', 'per_finisher', 'if_club_total', 'if_record', 'per_turnout', 'per_streak', 'per_day_km_over', 'per_overtake', 'if_all_days'}
def wager_row(r, i):
    """One wager. rule says how the page works it out (see README); who = names split by ';' (Name:1-3 limits to days 1 to 3)."""
    rule = (r.get('rule') or 'fixed').strip().lower()
    if rule not in RULES: report.append(f"  wager {r.get('no')}: unknown rule '{rule}', shown as fixed"); rule = 'fixed'
    who = []
    if (r.get('who') or '').strip() == '@abroad':   # everyone in abroad.csv, for the days they're away
        r = dict(r); r['who'] = ';'.join(f"{a['name']}:{a.get('from_day') or 1}-{a.get('to_day') or 10}" for a in read('abroad.csv') if a.get('name'))
    for x in (r.get('who') or '').split(';'):
        x = x.strip()
        if not x: continue
        m = re.match(r'(.+?)\s*:\s*(\d+)\s*-\s*(\d+)$', x)
        who.append([tidy(m[1]), int(m[2]), int(m[3])] if m else [tidy(x), 1, 10])
    day = r.get('day') or ''
    return {'no': r.get('no') or str(i + 1), 'wager': r.get('wager', ''), 'payer': tidy(r.get('payer')), 'rule': rule, 'who': who,
            'day': int(day) if day.isdigit() else (day.strip() or None), 'rate': num(r.get('rate')) or 0, 'cur': (r.get('currency') or 'ZAR').upper(),
            'fx': num(r.get('fx')) or 1, 'km': num(r.get('km')), 'count': num(r.get('count')), 'over': num(r.get('over')) or 0, 'amount': num(r.get('amount')) or 0,
            'status': (r.get('status') or '').lower(), 'note': r.get('note', '')}
people = {a[0] for a in D['acts']}
flagged = set()
import difflib
def check(name, where):
    now = {a[0] for a in D['acts']}
    KNOWN = now | set(globals().get('ids', {})) | set(D.get('extras', {}))   # runners, club members (by name), kids and pets
    if not name or name in now or name == 'Others' or (name, where) in flagged or name.lower() == 'tbc': return
    flagged.add((name, where))
    if name in KNOWN: report.append(f"  {where}: '{name}' has no km yet (fine if they only pay, or are still hidden on Strava)")
    else:
        near = difflib.get_close_matches(name, sorted(KNOWN), n=1, cutoff=0.75)
        report.append(f"  NAME CHECK {where}: '{name}' matches nobody" + (f" - did you mean '{near[0]}'?" if near else " (not in the club list or the export)"))
if D.get('preview'):   # the replay page also lists this year's wager book as it fills up
    load_aliases(os.path.join(HERE, '..', 'data', '2026'))
    f26 = os.path.join(HERE, '..', 'data', '2026', 'wagers.csv')
    if os.path.exists(f26):
        with open(f26, newline='', encoding='utf-8-sig') as fh:
            D['book_next'] = [wager_row({k.strip().lower(): (v or '').strip() for k, v in r.items() if k}, i) for i, r in enumerate(csv.DictReader(fh))]
if A.src != '2025' or os.path.isdir(side):
    w = read('wagers.csv')
    if w or A.src != '2025':
        D['wagers'] = [wager_row(r, i) for i, r in enumerate(w)]
    pay = read('payments.csv')
    if pay or A.src != '2025':
        D['payments'] = {}
        for r in pay:
            n = tidy(r.get('name')); v = num(r.get('amount'))
            if n.lower().startswith('other') or n.lower().startswith('anon'): n = 'Others'
            if n and v: D['payments'][n] = D['payments'].get(n, 0) + v
        # the full log (date, method) for runner cards; names are checked further down
        D['payment_log'] = [[tidy(r.get('name')), num(r.get('amount')), (r.get('date') or '').strip(), (r.get('method') or '').strip()] for r in pay if tidy(r.get('name')) and num(r.get('amount'))]
    hs = read('hosts.csv')
    if hs and (len(hs) != 10 or any(None in r or len(r) != len(hs[0]) for r in hs)): sys.exit('hosts.csv is damaged: it needs 10 rows with the same columns (a comma inside a value must be in quotes)')
    if hs: D['hosts'] = [{k: (v or 'TBC') if k in ('meeting_point', 'route', 'treats') else v for k, v in r.items()} for r in hs]
    # kids and pets have no Strava: one row per day they ran, paired with the parent or owner
    D['extras'] = {}
    for r in read('extras.csv'):
        n, kind, day, km = tidy(r.get('name')), (r.get('kind') or '').lower(), r.get('day', ''), num(r.get('km'))
        if not n or kind not in ('kid', 'pet') or not day.isdigit() or not km: report.append(f"  extras: skipped row {r}"); continue
        D['extras'][n] = {'kind': kind, 'owner': tidy(r.get('owner'))}
        D['acts'].append([n, int(day), round(km, 2), 'Run', None, None, None])
    # kids or pets who join every activity of an adult (links.csv: name,kind,owner): their km mirror the adult's, day by day
    # households.csv (name,bill_to): one bill for a family, kids, pets and adults alike (Who owes what, runner cards, pay buttons)
    D['households'] = {tidy(r['name']): tidy(r['bill_to']) for r in read('households.csv') if r.get('name') and r.get('bill_to')}
    linked = {}
    for r in read('links.csv'):
        n, kind, o = tidy(r.get('name')), (r.get('kind') or 'kid').lower(), tidy(r.get('owner'))
        if n and o: linked[n] = o; D['extras'][n] = {'kind': 'pet' if 'pet' in kind or 'dog' in kind else 'kid', 'owner': o}
    for n, o in linked.items():
        mine = [a for a in D['acts'] if a[0] == o]
        if not mine: report.append(f"  link: {n} -> {o}, but {o} has no activities yet")
        D['acts'] += [[n, *a[1:4], None, None, None] for a in mine]
    # Kobus's Retro_Joes_Manual_Run_Entries.csv (copied in as manual_entries.csv): kids and pets linked to an adult, and runners without Strava
    last = A.through if A.through is not None else (today - start).days
    seen_manual = set()
    for r in read('manual_entries.csv'):
        key = (r.get('entry_id') or '').strip() or (tidy(r.get('athlete_name')), (r.get('activity_date') or '')[:10], (r.get('source_activity_id') or '').strip(), r.get('distance_km'))
        if key in seen_manual: report.append(f"  manual entry duplicate ignored: {key}"); continue
        seen_manual.add(key)
        n, cat, km = tidy(r.get('athlete_name')), (r.get('participant_category') or '').lower(), num(r.get('distance_km'))
        try: day = (dt.date.fromisoformat((r.get('activity_date') or '')[:10]) - start).days + 1
        except ValueError: day = 0
        if not n or not km or not 1 <= day <= min(10, last): report.append(f"  manual entry skipped: {r.get('entry_id') or n} (day {day})"); continue
        kind = 'kid' if 'kid' in cat else 'pet' if 'pet' in cat or 'dog' in cat else None
        if n in linked: continue   # already mirrored from the adult's activities
        if not kind and (r.get('source_activity_id') or '').strip() in SCRAPED and tidy(r.get('source_athlete_name') or n) == n:
            report.append(f"  manual entry dropped: {n} day {day}, the scraper now has that activity"); continue
        if kind: D['extras'][n] = {'kind': kind, 'owner': tidy(r.get('owner') or r.get('source_athlete_name'))}
        typ = TYPES.get((r.get('activity_type') or 'run').strip().lower(), 'Run')
        D['acts'].append([n, day, round(km, 2), typ, None, None, None])
        if not kind: D.setdefault('manual_km', {})[n] = round(D.get('manual_km', {}).get(n, 0) + km, 2)   # for the independent recount
        report.append(f"  manual entry: {n} day {day} {km:.2f} km" + (f" ({kind} of {D['extras'][n]['owner']})" if kind else ''))
    D['crews'] = {tidy(r['name']): r['crew'] for r in read('crews.csv') if r.get('name') and r.get('crew')}
    att = defaultdict(list)
    for r in read('attendance.csv'):
        if r.get('day', '').isdigit() and r.get('name'): att[int(r['day'])].append(tidy(r['name']))
    D['attendance'] = {d: sorted(set(v)) for d, v in att.items()}
    D['turnout'] = {r['day']: int(r['count']) for r in read('turnout.csv') if (r.get('day') or '').isdigit() and (r.get('count') or '').isdigit()}   # head counts when there's no full name list (photo count)
# Strava profile links: the club roster (name, athlete_id), then the export's own ids, which win
ids = {}
roster = os.path.join(side, 'strava_ids.csv') if os.path.exists(os.path.join(side, 'strava_ids.csv')) else os.path.join(HERE, '..', 'data', '2026', 'strava_ids.csv')
if os.path.exists(roster):
    with open(roster, newline='', encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            if (r.get('athlete_id') or '').strip().isdigit(): ids[tidy(r['name'])] = r['athlete_id'].strip()
ids.update(globals().get('export_ids', {}))
D['transfers'] = sorted(TRANSFER)
D['strava'] = {n: i for n, i in ids.items() if n in {a[0] for a in D['acts']}}
# partner clubs (Bedfordview Athletics / BCC): which hosted runs they join, and their own runs on the other days
pp = os.path.join(side, 'partners.csv') if os.path.exists(os.path.join(side, 'partners.csv')) else os.path.join(HERE, '..', 'data', '2026', 'partners.csv')
D['partners'] = []
if os.path.exists(pp):
    with open(pp, newline='', encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            if None in r or not (r.get('day') or '').isdigit(): sys.exit('partners.csv is damaged: one row per day with the same columns (quote any value that has a comma)')
            D['partners'].append(dict(r, day=int(r['day']), joins_rj=(r.get('joins_rj') or '').lower() == 'yes'))
for w in D['wagers']:
    check(w['payer'], 'wager payer')
    for n, *_ in ([] if w['rule'] == 'crew_rank' else w.get('who', [])): check(n, f"wager {w['no']}")   # crew_rank names a crew, not a runner
for n in D.get('payments', {}): check(n, 'payment')
for n in D.get('crews', {}): check(n, 'crew')
for n, v in D.get('extras', {}).items():
    if v['owner']: check(v['owner'], f'owner of {n}')
for d, v in D.get('attendance', {}).items():
    for n in v: check(n, f'attendance day {d}')

if A.src != '2025':
    through = A.through if A.through is not None else (today - start).days
    D['through'] = max(0, min(10, through))
    D['final'] = A.final
    if D['through'] == 0: sys.exit('No complete challenge day yet (Day 1 is complete from 2 December). Keep the preview page up; nothing written.')
    late = [a for a in D['acts'] if a[1] > D['through']]
    if late: report.append(f"  {len(late)} activities from day {D['through'] + 1}+ held back until that day is complete")
D['target'] = A.target
D.pop('runs', None)
from zoneinfo import ZoneInfo
D['updated'] = dt.datetime.now(ZoneInfo('Africa/Johannesburg')).strftime('%Y-%m-%dT%H:%M:%S')
json.dump(D, open(A.out, 'w'), separators=(',', ':'), ensure_ascii=False)
print(f"{A.out}: {len(D['acts'])} activities, {len({a[0] for a in D['acts']})} people, through day {D.get('through')}, final={D.get('final')}")
print('\n'.join(report) or 'nothing to flag')
