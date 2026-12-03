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
| `manual_entries.csv` | Retro_Joes_Manual_Run_Entries Google Sheet (Drive id 1ki3jO-8Lf6vG68v0VZQKNajuv9x1PV6j49KOonoWNzE, export as CSV), copied in each refresh | Kids and pets (participant_category RJ Kid / RJ Pet, billed to `owner` or else `source_athlete_name`) and runners without Strava |
| `links.csv` | name,kind,owner | A kid or pet who joins every activity of an adult: km mirror the adult's, billed to the adult |
| `participants.csv` | name | Sign someone up by hand (they never rename their runs). Everyone else signs up by putting "RJ" or "Retro" in the name or description of any run in the 10 days; build with `--everyone` to count all club members |
| `strava_ids.csv` | name, athlete_id | Club roster from Kobus, for the Strava profile link on each runner's card (the export's own ids take precedence) |
| `partners.csv` | day, club, joins_rj, time, name, meeting_point, meeting_url, route_url, km, note | Bedfordview Athletics (BCC): `yes` = joins our hosted run that day; otherwise their own run, shown as an alternative on the host card |
| `hosts.csv` | day, date, weekday, time, host, meeting_point, meeting_url, route, route_url, treats, turnout_2025 | Hosted-run details as hosts send them |

Names must match the Strava name. Words typed in capitals are tidied automatically.

## Tests

`tools/test/gen.py` makes a fake 120-runner challenge export with the usual problems in it. `verify.py` recomputes the totals straight from the export; `tpage.js` checks the built page against them and against JavaScript errors.

## Visit counts

The GitHub site sends one small anonymous count per tab view (tab, phone or desktop, WhatsApp or direct, first visit of the day) to the `rj1010_hits` table in Supabase project WvdS. No names, IP addresses, cookies or IDs. The page's key can only add rows, never read them. Counting is off on the claude.ai copy, in automated tests, and on any device that has opened the site once with `?nostat`.


## Wagers (data/2026/wagers.csv)

Columns: no, wager, payer, rule, who, day, rate, currency, fx, km, count, amount, status, note. The page works each one out from the morning's results and shows the sum under the wager.

| rule | pays | uses |
|---|---|---|
| fixed | amount | amount |
| per_km_over | rate × km above `over` km on each day, for the names in `who` | rate, who, over |
| per_km_over_total | rate × km above `over` km in total over the 10 days | rate, who, over |
| per_day_run | rate × days each name in `who` logs a run or walk | rate, who |
| per_hosted | rate × hosted runs the name is on the attendance list for (`Name:1-4` limits the days) | rate, who |
| if_total | amount if the names in `who` reach `over` km between them | who, over, amount |
| per_day_beat | rate × days that beat last year on club km and/or hosted-run turnout | rate |
| per_km | rate × km of the names in `who` (`Name:1-3` = days 1 to 3 only), or the `km` column when the km can't come from Strava (e.g. "run together") | rate, who or km, currency, fx |
| per_count | rate × `count` (e.g. dinner head count) | rate, count |
| per_attendee | rate × runners on the `day` attendance list | rate, day |
| per_new_finisher | rate × first-timers who reach 100 km | rate |
| if_100 | amount if everyone in `who` reaches 100 km (`TBC` = name still to come) | who, amount |
| if_ahead_alltime | amount if the first name in `who` passes the second on all-time 10/10 km | who, amount |
| if_yes | amount (or rate × count, or rate × names in `who`) when `status` is yes (no = lost, blank = open) | amount, status |

Non-rand pledges: set `currency` (EUR) and `fx` (rand per unit). A counting wager with status `pending` (a crown, a video) is worked out but not owed until it's confirmed: set status to yes. Open conditional wagers don't count towards the pledged total until they happen.

## Name aliases (data/2026/aliases.csv)

strava_name,name. Maps a Strava display name to the name used in past years so history, profiles and the first-timer tag line up (e.g. Diego Raul Hamuy Blanco -> Diego Hamuy Blanco).


## Which Kobus files to use (every refresh)

From 2 Dec evening, Kobus keeps the two inputs in the **Production** subfolder (12rogqcKfK39popkNsA2XRQCMmgBfbhQ7): strava_profiles_test.xlsx (scraped activities) and Retro_Joes_Manual_Run_Entries.csv (a native Google Sheet despite the name: export it as CSV). Read both from there. If either can't be read, keep the last good copy (data/2026/manual_entries.csv stays as it was) and say which failed. Otherwise, take the newest file of each kind in Kobus's Drive folder (1_Y_efDQC2gQAWIU01Y-GNsjxjk9xtB9G), searched by name and sorted by modified time, never a remembered file id: names and formats change (versions _v2, _v3; CSV vs Google Sheet).

| kind | title contains | use |
|---|---|---|
| activities | strava_profiles | the export (Activities sheet) |
| manual entries | Manual_Run_Entries | copy to data/2026/manual_entries.csv (export a Sheet as CSV) |
| roster | Approved_Candidates | only to report club members not being scraped |


## Daily routine (agreed 2 Dec)

1. **Morning refresh, about 07:15** (or when Warren says "refresh"): Kobus's scrape runs at 03:00 with an agent watching it, and his roster is rebuilt each evening. Find the newest files of each kind in his folder **and its Daily Archive subfolder** (backfills land there), then `tools/refresh.sh <export.xlsx>`. It builds, runs the page check, pushes to GitHub, and prints the morning pack.
2. **One morning pack to Warren:** the recap to post, the not-opted-in list for him to approve (he replies with names, they go into participants.csv), club members not scraped, wagers settled overnight, anything odd.
3. **One batch of changes a day**, around 13:00 or when Warren says "batch": attendance, push-ups, wager updates, and queued wagers (only once there are 5 or more; the queue lives in the go-live plan doc).
4. **GitHub only.** The claude.ai copy is frozen as a backup and no longer republished.


## Checks before every publish (tools/refresh.sh)

0. **Scrape status** (tools/check_status.py, from 4 Dec): download Production/scrape_status.json and pass `STATUS=<path> FILE_ID=<workbook id> REV=<workbook revision>`. Only a `complete` scrape for today's window, whose id and revision match `live_file_id` and `live_revision`, is built. `partial` = keep the last verified export (data/2026/builds and the previous download), report `profiles_not_covered` and the coverage report link; manual-sheet changes can still be rebuilt against that export. Missing, stale or mismatched = alert Warren.
1. **Build** (build_data.py): refuses broken host rows or columns; reports opt-ins, skipped rows, hidden activities from Kobus's Profile Coverage tab (visible_unreadable_count > 0), and **NAME CHECK** lines (a name in attendance, wagers, crews or opt-ins that matches nobody, with the closest match).
2. **Recount** (tools/test/recount.py): every runner's km recomputed straight from the export by Strava athlete id, written separately from the build. Any mismatch stops the publish.
3. **Guard** (tools/guard.py): compared with the last published build (data/2026/builds/latest.json). Stops if club km for published days fell more than 2%, a runner disappeared, or someone's km for a past day dropped. FORCE=1 overrides.
4. **Page check** (tools/test/ux.js): new-visitor walkthrough on a phone screen. Any issue stops the publish.
5. **Snapshot**: each published build is kept as data/2026/builds/dayN.json, so any day can be audited or rolled back.

The checks live in the repo (tools/test, setup: `bash tools/test/setup.sh`), not in a scratch folder.
