# RJ 10/10 Challenge dashboard

Public dashboard for the Retro Joes Athletics Club 10/10 Challenge (1 to 10 December), raising money for the Ruth First and Theo Jackson funds.

The page is a single self-contained `index.html`, rebuilt each day from the Strava export and published with GitHub Pages.

## Daily refresh (07:00, 2 to 12 December)

Kobus drops the day's export (`Activities` sheet, same columns, walks and hikes included) in the Drive folder by about 06:30. Then:

```
python3 tools/build_data.py export.xlsx 2026-12-01 /tmp/d.json      # through = yesterday, worked out from today's date
python3 tools/make_site.py /tmp/d.json index.html
```

`build_data.py` prints what it skipped (wrong type, outside 1 to 10 Dec, duplicates, zero or impossible distances) and any names in the side files it can't match. Read that before pushing.

Add `--final` from 07:00 on Saturday 12 December. Before 2 December it refuses to build, so the preview stays up.

## Hand-kept files: `data/2026/`

| File | Columns | From |
|---|---|---|
| `wagers.csv` | no, wager, payer, amount | Warren forwards wagers as they're made |
| `payments.csv` | name, amount, date, note | Warren forwards who paid; one row per payment, repeats add up. Use `Others` for donations not linked to a runner |
| `crews.csv` | name, crew | Runners who team up; everyone else is in a surname crew |
| `attendance.csv` | day, name | Hosts' lists of who came to each hosted run |
| `extras.csv` | name, kind, owner, day, km | Kids (`kid`) and pets (`pet`) without Strava, one row per day; their R1/km and R2 shortfall go on the parent's or owner's bill |
| `participants.csv` | name | Sign someone up by hand (they never rename their runs). Everyone else signs up by naming any run in the 10 days "RJ 10/10 ..."; build with `--everyone` to count all club members |
| `strava_ids.csv` | name, athlete_id | Club roster from Kobus, for the Strava profile link on each runner's card (the export's own ids take precedence) |
| `partners.csv` | day, club, joins_rj, time, name, meeting_point, meeting_url, route_url, km, note | Bedfordview Athletics (BCC): `yes` = joins our hosted run that day; otherwise their own run, shown as an alternative on the host card |
| `hosts.csv` | day, date, weekday, time, host, meeting_point, meeting_url, route, route_url, treats, turnout_2025 | Hosted-run details as hosts send them |

Names must match the Strava name. Words typed in capitals are tidied automatically.

## Tests

`tools/test/gen.py` makes a fake 120-runner challenge export with the usual problems in it. `verify.py` recomputes the totals straight from the export; `tpage.js` checks the built page against them and against JavaScript errors.

## Visit counts

The GitHub site sends one small anonymous count per tab view (tab, phone or desktop, WhatsApp or direct, first visit of the day) to the `rj1010_hits` table in Supabase project WvdS. No names, IP addresses, cookies or IDs. The page's key can only add rows, never read them. Counting is off on the claude.ai copy, in automated tests, and on any device that has opened the site once with `?nostat`.
