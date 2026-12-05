# Queued slip (Football IQ dashboard)

One shared draft slip, kept on the server, so James's phone and desktop show the same legs and a bot can pre-load it. He adds or
removes legs, then presses Send. Sending is the **unchanged** slip intake and instant trade-bot trigger (`POST /api/slips`).
Added Dec 5 2026. Football numbers only: the draft carries no prices, tickers or market data.

## What the page does
- The slip panel is now titled **Queued slip**. It is the same basket as before (tap any Over/Under/Yes/No or game bet to add a
  leg, ✕ to remove, Clear all), but it is saved to the server ~0.7 s after each change and re-read every 20 s and whenever the tab
  comes back to the front.
- A status line says **Saved for all your devices · time**, or **Saved on this device only** with a **Sync across devices**
  button when this device has no slip passcode yet (the same passcode Send and My bets use; entered once, kept on the device).
- If a bot pre-loaded the slip, a yellow note says **Pre-loaded for you: …** and the legs are editable like any others.
- After Send the legs clear and the panel shows **Last sent 11:43 AM: 4 legs, combo, $10 paper (received)**.
- If the server copy changed somewhere else, the server copy wins and a toast says so. Offline, the basket still works locally and
  syncs when it can.
- Not shown: price or payout estimates. The page deliberately never sees prices (RULES.md #1); it shows leg count and the model chance
  (product of leg chances in Combo mode) as before.

## Server pieces
| piece | what |
|---|---|
| `dashboard/netlify/lib/draft.mjs` | pure state machine: put / load / claim / done / release, loader leg resolution (reuses the intake's `validateAgainstSlate`) |
| `dashboard/netlify/functions/slip_draft.mts` | `/api/slip-draft` HTTP layer; conditional Blobs writes (`onlyIfMatch` etag) |
| `dashboard/netlify/lib/env_guard.mjs` | preview isolation (below) |
| `dashboard/scripts/load_queued_slip.mjs` | bot/script loader (writes the same Blobs row) |
| Blobs store `slip-draft`, key `current` | the one draft row (`slip-draft-preview` on previews) |

Endpoints (all need header `X-Slip-Passcode`; the draft shows his picks, so GET is passcode-only like the My bets list):
- `GET /api/slip-draft` -> `{draft}` (or `null`)
- `PUT /api/slip-draft` `{base_rev, legs, mode, paper, stake_usd, note, season, week}` -> 200 new row, or 409 `stale` / `submitting` with the current row
- `POST /api/slip-draft/load` `{legs:[{player,stat,side,threshold,team?,game_id?} | {line_id,side,threshold}], mode?, paper?, stake_usd?, note?, replace?(default true), strict?, by?, loaded_note?}`
- `POST /api/slip-draft/claim` `{rev}` -> `{claim:{slip_id, created_at, again}}`
- `POST /api/slip-draft/done` `{slip_id, outcome}` and `POST /api/slip-draft/release` `{slip_id}`

## Submit and the double-submit guard
1. Press Send (live sends still show the existing confirm). The page saves any unsaved edit, then calls `claim` with its revision.
2. The server hands out **one** `slip_id` + `created_at` for this draft and marks it `submitting`. A second tap, a second device, or a retry
   gets the **same** id back (`again:true`). While a claim is live (3 min) edits and bot loads are refused (409).
3. The page posts the slip to the unchanged `/api/slips` with that id. The intake is idempotent on `slip_id` and also blocks identical
   content for 5 minutes, so the two layers together cannot make two bets.
4. Intake accepted (or "already had it") -> `done`: legs clear, `last_submitted` recorded. Intake refused -> `release`: legs kept, draft
   editable again. The page writes the pending `done`/`release` to local storage first and retries it on the next sync, so a dropped
   connection cannot leave the draft stuck. A claim abandoned for more than 3 minutes no longer blocks edits.
5. If the draft endpoint is unreachable, Send falls back to the old path (local pending-id retry guard) rather than blocking a real send.

## Loading a slip for James (bot or script)
```
cd dashboard && node scripts/load_queued_slip.mjs spec.json            # replace the basket
node scripts/load_queued_slip.mjs spec.json --dry-run                   # resolve and print, write nothing
node scripts/load_queued_slip.mjs --show                                # print the current queued slip
node scripts/load_queued_slip.mjs --clear
```
`spec.json` example:
```json
{ "legs": [ {"player":"Jared Goff","stat":"pass yds","side":"over","threshold":250},
            {"player":"Amon-Ra St. Brown","stat":"anytime TD"},
            {"stat":"game winner","team":"DET"},
            {"stat":"spread","team":"DET","side":"over","threshold":2.5} ],
  "mode":"combo", "paper":true, "stake_usd":10, "by":"Football bot", "loaded_note":"4 legs from the model" }
```
Rules: every leg is checked with the intake's own slate checks (on the current slate, not on a finished game, a real model chance); refused legs are
listed with the reason and skipped (`"strict":true` refuses the whole load instead). `paper` defaults to the draft's current value, and a new draft
starts as paper; `"paper": false` pre-selects Live, and the page still asks James to confirm a live send. The loader never sends a slip and never
touches the trade bot. Credentials: the Netlify token file `/workspace/.secrets/netlify_teadaddy_token` (name only, read at run time, never printed) and site id
`36d4d633-e8b6-411c-a9a6-5f492192dba4` (Tea Daddy). The same payload works over HTTP at `/api/slip-draft/load` for anything that can pass the
passcode header (the Private site's Netlify login blocks plain scripts, which is why the loader writes to Blobs directly).

## Preview safety
Deploy previews / branch deploys / `netlify dev` share the site's Blobs stores with production. In those contexts (`deploy-preview`, `branch-deploy`,
`dev`) the slip stores are suffixed `-preview` (`trade-slips-preview`, `slip-dedupe-preview`, `slip-draft-preview`) and the Notte kick is skipped, so a
test send can never reach the trade bot. Any other context (including an unexpected value) behaves exactly like production, so a real slip is never
swallowed. The page shows a PREVIEW banner when the server says it is a preview.

## Tests
- `cd dashboard && npx --yes tsx tests/slip_draft_test.mts` (44 checks): gate, revisions and stale writes, loader rules, claim/done/release, double send, preview isolation.
- Browser: `npx tsx tests/queued_slip_harness.mts 4180 /tmp/qs-blobs &` then `/workspace/.pwenv/bin/python tests/queued_slip_ui.py --blobs-ctx <ctx from the READY line> --out <dir>` (Firefox, phone and desktop viewports; real functions on a local Blobs server).
- `tests/netlify_functions_test.mts` (existing intake tests) still passes unchanged.

## Undo
Revert the PR. The `slip-draft` blob is inert without the page code; the `-preview` stores only ever hold test rows.
