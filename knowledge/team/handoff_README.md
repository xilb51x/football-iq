# Nightly handoff to Project Manager, now titled Chief Operations Officer (James, Oct 26 2026; updated Oct 27 2026)
When: every night at 1:00 AM ET, each bot's handoff runs once (see how below).
What: each bot writes /workspace/knowledge/handoff/<YYYY-MM-DD>/<bot>.md listing:
- Incomplete tasks (what, why not done, next step, who/what blocks it)
- Requests received that are not finished
- Unanswered questions (asked of James or of another bot, and when)
Format per item, one line: ITEM | type(task/request/question) | owner | blocked-by | next step | first seen date
Keep it short. Empty = write "none". Do this as part of a turn you already take around then, or the first turn after 1 AM. Do not wake other bots for it.

Project Manager then scores every item and writes /workspace/knowledge/handoff/<date>/SCORED.md:
- Completion score 0-100 (0 not started, 25 started, 50 half done, 75 waiting only on a small step, 100 done)
- Priority (ROI/urgency, 1-5), Age in days, Blocker type (James hands / another bot / tool / time)
- Items stuck over 3 days or blocked on James get flagged; James-hands items feed the Monday checklist with a recommended default.
Chief of Staff reads SCORED.md in the Monday review. No daily message to James unless something is urgent.


## Updates (Oct 27 2026)
- Applies to every bot, including the newer ones (Marketing and Tech sub-bots, Maker Shop, Dog Trainer, and others). Bots are renamed to titles; the scorer is the Chief Operations Officer.
- Needs from James go only to Chief of Staff (what, why, recommended default). Bots never message James; James-hands items feed the Monday checklist.
- The 1 AM request is sent held (no wake). Write your file in the first turn after it arrives; if you are idle, nothing is needed.
- Add one line to each item if it is a Grok-usage drain: DRAIN | what | proposed script or tool.

## SOP check rule (COO, Oct 29 2026, per Chief of Staff)
The new-bot SOP check must skip group chats (Card Club, Parlay Lab, Trading Dashboard, New LOB, Health & Wellness; any agent profile that is a room, not a bot) and must recognise former file names (aliases such as side-hustle, budget-manager, stock-option-screener, Marketing). Use Technology's checker `technology/sopgap/bots.py` (exists check, alias aware, never overwrites) instead of a hand check; alias map is in `technology/sop-gap-fix-20261029.md` ("Resolved by alias").
