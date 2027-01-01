# Queued slips (Football IQ dashboard)

Several draft slips, kept on the server, so James's phone and desktop show the same list and a bot can pre-load them. He adds or removes
legs, moves legs between slips, then presses Send on whichever slip is ready. Sending is the **unchanged** slip intake and instant trade-bot
trigger (`POST /api/slips`). v1 (one draft) shipped in PR #88 on Dec 5 2026; v2 (this doc) is the multi-slip upgrade he asked for at 11:57 AM ET.
Football numbers only: slips carry no prices, tickers or market data, and the page never shows a price or payout.

## What the page does
- **Slips panel** (bottom drawer on a phone, sidebar on desktop; about 12-13 px type so a whole slip fits a 390 px screen). One card per
  open slip. The folded row is: name, leg count, combined model chance (Combo) or "per leg" (Singles), PAPER / LIVE tag, and a state badge
  (`sending…`, `⚠ 2` legs need attention, `bot` = pre-loaded by a bot). Tap the row to fold or unfold. A new slip opens and the others fold up.
- **Adding picks:** the slip marked **Adding here** (blue) receives every tap on a pick button. There is also an **Adding picks to** selector with
  **+ New slip** above the board, so you can switch slips without opening the drawer. Tapping a pick again removes it from the active slip.
  A pick that is already in any slip shows a small white tag in its corner (`1`, `2`, or initials for custom names; hover for full names), and a
  purple outline when it is in a slip other than the active one.
- **Each leg is one tight row:** player or team, `O 250 pass yds` / `Yes TD` / `BBB to win`, the model chance, then the game and kickoff
  (`AAA@BBB · Sun 1:00p`, Eastern). **⇄** opens *Move to* / *Copy to* chips (every other slip, plus *+ new slip*). **✕** removes the leg in one tap.
- **Flags** (only what the page really knows, there is no injury feed): `LIVE` (game kicked off, still sendable like before), `FINAL` (game over),
  `role unsure` (the model marks the player's role uncertain, i.e. not on the published list), `not on slate` (the line no longer exists, e.g. the
  game re-froze), `no model chance`. Anything but LIVE **blocks Send** with a plain-words reason until the leg is removed. Nothing is dropped silently.
  A true out/questionable status is **not** on the page today; `role unsure` is the closest signal.
- **Per slip:** Combo/Singles, Paper/Live, stake (defaults to $0.50, James's usual exact-stake combo; chips $0.50/$5/$10/$25 or typed), note, Rename, Copy, Delete, and its own **Send paper combo / Send LIVE combo** button.
  Names must be unique; new slips are auto-named *Slip 1, Slip 2…*. Paper is the default; LIVE still asks for confirmation.
- **Sent section** (below the list): a sent slip moves here, read-only, with the sent time, mode, stake, and the trade bot's status when the bot answers
  (read from `GET /api/slips`). *Copy to a new slip* and *Remove from list* are the only actions. The newest 60 are kept.
- A status line says **Saved for all your devices** or **Saved on this device only** (+ **Sync across devices**) when the device has no slip passcode.
- Limits: 40 open slips, 200 legs each (server-enforced).

## Sync and conflicts
Every slip has its own revision, so editing different slips on two devices never collides. Edits save ~0.7 s after the last change and the page
re-reads every 20 s and when the tab returns. If the same slip changed elsewhere meanwhile, the page **replays only this device's own changes**
(legs added/removed, fields changed) on top of the newer server copy and saves again, so neither side's edit is lost (a toast says so). A slip that is being
sent or already sent elsewhere is adopted as-is. Deleting a slip on one device removes it on the others. Offline everything keeps working locally and syncs later.
The first load of the v2 page turns the old single basket into *Slip 1*; the v1 server draft (`slip-draft/current`) is migrated into the list the same way and
left untouched in Blobs.

## Server pieces
| piece | what |
|---|---|
| `dashboard/netlify/lib/draft.mjs` | pure state machine over one book: put / create / delete / move / load / claim / done / release |
| `dashboard/netlify/functions/slip_draft.mts` | `/api/slip-draft` HTTP layer; conditional Blobs writes (`onlyIfMatch`/`onlyIfNew`, retried) |
| `dashboard/netlify/lib/env_guard.mjs` | preview isolation (below) |
| `dashboard/web/slips.js` | the whole slips client (list, picker bar, sync, Send); `app.js` keeps the board |
| `dashboard/scripts/load_queued_slip.mjs` | bot/script loader (writes the same Blobs document) |
| Blobs store `slip-draft`, key `book` | ONE document holding every slip (so move/create/delete are atomic); `slip-draft-preview` on previews |

Endpoints (all need header `X-Slip-Passcode`; GET is passcode-only like the My bets list, since the slips show his picks):
- `GET /api/slip-draft` -> `{book:{rev, slips:[...]}, env}`
- `PUT /api/slip-draft` `{id, base_rev, name?, legs, mode, paper, stake_usd, note, season, week}` -> 200 (base_rev 0 creates), or 409 `stale` / `sent` / `submitting` / `name_taken` / `too_many`, 404 `gone`
- `POST /api/slip-draft/create` `{name?, from?}` (copy a slip, even a sent one) · `/delete` `{id}` · `/move` `{from, to|"new", line_id, copy?}`
- `POST /api/slip-draft/load` `{slip?: name-or-id, legs:[...], mode?, paper?, stake_usd?, note?, replace?, strict?, by?, loaded_note?}` (bot pre-load; refused if that slip is already sent)
- `POST /api/slip-draft/claim` `{id, rev}` -> `{claim:{slip_id, created_at, again}}` · `/done` `{id, slip_id, outcome}` · `/release` `{id, slip_id}`

## Send and the per-slip double-submit guard
1. Send on a slip: the page saves any unsaved edit, then `claim`s that slip at its revision.
2. The server hands out **one** `slip_id` + `created_at` for that slip and marks it `submitting`. A second tap, a second device, or a retry gets the
   **same** id back. While a claim is live (3 min) that slip refuses edits and loads (409); other slips are unaffected, and Send on another slip is independent.
3. The page posts the slip to the unchanged `/api/slips` with that id. The intake is idempotent on `slip_id` and also blocks identical content for 5 minutes.
4. Accepted (or "already had it") -> `done`: the slip becomes **sent** (legs kept, read-only, moves to Sent). Refused -> `release`: legs kept, editable again.
   The pending `done`/`release` is written to local storage first and retried on the next sync. A claim abandoned for 3 minutes stops blocking.
5. If the draft endpoint is unreachable, Send falls back to a local pending-id retry guard (per slip) rather than blocking a real send, and the slip still moves to Sent on that device.

## Loading slips for James (bot or script)
```
cd dashboard && node scripts/load_queued_slip.mjs spec.json                  # one slip, or several (see below)
node scripts/load_queued_slip.mjs spec.json --slip "Sunday early"            # name/override the slip for a single-slip spec
node scripts/load_queued_slip.mjs spec.json --dry-run                        # resolve and print, write nothing
node scripts/load_queued_slip.mjs --show                                     # list ALL slips (open and sent) with legs
node scripts/load_queued_slip.mjs --delete "Sunday early"                    # delete one slip by name or id
```
`spec.json`, one slip or several:
```json
{ "slips": [
  { "slip": "Sunday early", "mode": "combo", "paper": true, "stake_usd": 0.50, "loaded_note": "4 legs from the model",
    "legs": [ {"player":"Jared Goff","stat":"pass yds","side":"over","threshold":250},
              {"player":"Amon-Ra St. Brown","stat":"anytime TD"},
              {"stat":"game winner","team":"DET"},
              {"stat":"spread","team":"DET","side":"over","threshold":2.5} ] },
  { "slip": "Night games", "legs": [ ... ] } ],
  "by": "Football bot" }
```
Rules: `slip` is a name or id (case-insensitive). An existing open slip is updated (legs replaced; `"replace": false` adds), a new name creates a slip, no name creates
the next *Slip N*. A slip already sent is read-only (load into a new name). Every leg is checked with the intake's own slate checks (on the current slate, game not finished,
a real model chance); refused legs are listed with the reason and skipped (`"strict": true` refuses the whole slip). `paper` defaults to the slip's current value and a
new slip is paper; stake defaults to the slip's current value and a new slip is $0.50; `"paper": false` pre-selects Live and the page still asks James to confirm. The loader never sends and never touches the trade bot. Credentials:
the Netlify token file `/workspace/.secrets/netlify_teadaddy_token` (name only, read at run time, never printed) and site id `36d4d633-e8b6-411c-a9a6-5f492192dba4` (Tea Daddy).
The same payload works over HTTP at `/api/slip-draft/load`.

## Preview safety
Deploy previews / branch deploys / `netlify dev` share the site's Blobs stores with production. In those contexts (`deploy-preview`, `branch-deploy`, `dev`) the slip stores
are suffixed `-preview` (`trade-slips-preview`, `slip-dedupe-preview`, `slip-draft-preview`) and the Notte kick is skipped, so a test send can never reach the trade bot.
Any other context (including an unexpected value) behaves exactly like production. The page shows a PREVIEW banner when the server says it is a preview.

## Tests
- `cd dashboard && npx --yes tsx tests/slip_draft_test.mts`: gate, per-slip revisions, names, create/copy/delete/move, loader by name, per-slip claim guard, sent read-only, limits, v1 migration, preview isolation.
- Browser: `npx tsx tests/queued_slip_harness.mts 4180 /tmp/qs-blobs &` then `/workspace/.pwenv/bin/python tests/queued_slip_ui.py --blobs-ctx <ctx from the READY line> --out <dir>` (Firefox; phone + desktop; real functions on a local Blobs server; needs a fresh blobs dir each run). It covers two slips on a phone, desktop sync, rename, concurrent edits, move/copy, bot loader, flagged leg, two devices tapping Send at once, Sent section, delete, no-passcode device.
- `tests/game_status_test.mjs` (flags on live/final games), the display-layer isolation test in `dashboard/tests` (the pick and slip code never reads the activity labels; it now scans `app.js` + `slips.js`), `netlify_functions_test.mts` (intake) pass. `tests/ui_sweep.py` selectors were updated to the new ids but it needs Chromium (not on the box) and was not run.
- Local Blobs test servers return no etags, so true concurrent-write protection is verified on the real preview, not in the harness (the page serialises its own saves).

## Undo
Revert the PR. The `slip-draft` blobs are inert without the page code (`current` is never modified); the `-preview` stores only hold test rows.


## Slip tab UX v1.3 (Dec 19 2026, PR #178; merged and deployed Dec 20 2026 after James said go, t1231u)
- **Row tag = PAPER/LIVE toggle.** `.qtag-btn` on each queued row; tap flips `paper` and saves. Does not expand the slip. Disabled while sending. Sent rows keep a plain read-only tag.
- **Row Submit.** `.qs-qsend` replaces "Add here". Label `Submit $X` / `Submit LIVE $X` (slip stake, default $0.50). Calls `quickSubmit(id)` -> `submit(id)`, so all `sendBlocker` checks, the one server `slip_id` claim and the LIVE confirmation prompt are unchanged. A refusal is repeated as a warning toast (the in-slip message is hidden while folded). Which slip receives board taps is still chosen with "Adding picks to" (`#addToSel`); the active slip keeps its blue border.
- **Top action bar** (`.qtop`) on an expanded slip: Rename, Duplicate (was Copy: new slip with the same legs), Copy into..., Merge into..., Delete; then mode, Paper/Live, stake; then the legs. Send stays at the bottom.
- **Copy into... / Merge into...** open a picker of the other open slips (`Name · N legs · paper/LIVE · +added`; a LIVE target is marked when the source is paper). Merge asks `Merge "A" into "B"? "A" will be deleted.` Copying/merging a paper slip into a LIVE slip asks first.
- **Server:** `POST /api/slip-draft/merge` body `{from, to, delete_source?, by?}` (passcode). `delete_source: true` = merge. One conditional book write. 400 same slip / bad body, 404 missing slip, 409 `sent` / `submitting` if either slip is sent or being sent, 422 `too_many_legs` if the result would pass 200. Target keeps its own leg when both hold the same `line_id`; keeps its mode, paper/live and stake. Response adds `merge: {added, skipped, conflicts, deleted}`. The page saves unsaved edits of both slips first; if that fails (offline) nothing changes.
- **Names on phones:** at <= 420 px the collapsed slip name wraps to 2 lines.
- **Tests:** `tests/slip_draft_test.mts` adds 15 merge checks (copy into, conflict kept, target mode/stake kept, source kept/deleted, one write, same slip, missing, passcode, submitting, sent, 200 cap). `tests/slip_ux_ui.py` (needs `tests/queued_slip_harness.mts` on a fresh blobs dir) checks the row toggle, quick Submit (paper sends once; LIVE asks; refusal toast), top bar position, Copy into, Merge into with cancel, long names at 360 px, Sent read-only.

## Bulk edit, slips.js 1.7 (Dec 31 2026)
- James: "a button so I can switch all slips to live and adjust all slips price ... keep [the single-slip controls] in case I want to edit a single slip".
- An "All N slips" bar sits under "Saved for all your devices" when 2+ slips are open. It has **All paper / All live** and **Stake $** chips ($0.50, $5, $10, $25) plus a custom box with **Set all** (Enter works too).
- It changes every open slip (not sent, not being sent); a slip mid-send is left as is and named in the toast. Per-slip PAPER/LIVE tags, the Paper/Live switch and stake chips inside a slip are unchanged.
- **All live** asks once: "Switch N queued slips to LIVE? Total stake $X ...". A stake change while any slip is LIVE asks once with the new LIVE total. Paper changes never ask.
- Bulk edits never send. Submit / Submit all stay separate taps. Each changed slip is saved through the same debounced path as a single edit (dirty + `queueSync` -> `/api/slip-draft`).
- Test: `node dashboard/tests/slip_bulk_edit_test.mjs` (28 checks).

## Waiting on the bot, slips.js 1.8 (Dec 31 2026)
- A sent slip the trade bot has not touched (status received/matching, no bot message) 10+ min after it was sent shows "waiting on bot · N min", and a banner above the queue counts them. Display only.
- The usual cause is the bot's live permission: NCB `778050_bettingdb` > `betting_meta` > `lease:football_trade_bot` > `expiry`. When it passes, every bot run is skipped and nothing is written. Renewing it is James's step.
- The page also warns 5 days before the permission ends, once the bot stamps `bot_lease_expiry` on the slips it reports (bot 2.7.4+).
