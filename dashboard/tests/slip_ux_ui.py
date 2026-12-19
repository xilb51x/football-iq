#!/usr/bin/env python3
"""Browser test for the Slip tab UX v1.3 (Playwright, 360px phone). Needs tests/queued_slip_harness.mts running (local Blobs, preview mode).
  npx tsx tests/queued_slip_harness.mts 4180 /tmp/qs-blobs &      then
  /workspace/.pwenv/bin/python tests/slip_ux_ui.py --url http://127.0.0.1:4180 --out /tmp/slip-ux-shots
Proves: the row PAPER/LIVE tag toggles without expanding the slip and saves; the row Submit sends through the unchanged /api/slips
(paper, $0.50 default) and a LIVE slip still asks for confirmation (cancel = nothing sent); a refused quick Submit shows the reason
as a toast; the expanded slip has Rename / Duplicate / Copy into / Merge into / Delete + mode / paper-live / stake at the TOP;
Copy into keeps the source, Merge into deletes it (after "Merge A into B? A will be deleted."), duplicates are skipped and counted,
the target keeps its own leg on a conflict and keeps its mode/stake; long names stay readable on a 360px screen."""
import argparse, json, os, time, urllib.request
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:4180"); ap.add_argument("--out", required=True)
ap.add_argument("--pass", dest="pw", default="harness-passcode-123456")
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
errs = []
def check(ok, msg):
    print(("ok   " if ok else "FAIL ") + msg)
    if not ok: errs.append(msg)
def api(method, path, body=None):
    req = urllib.request.Request(a.url + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"X-Slip-Passcode": a.pw, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r: return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")
def book(): return api("GET", "/api/slip-draft")[1].get("book", {"slips": []})
def srv(name): return next((s for s in book()["slips"] if s["name"] == name), None)
def intake(): return api("GET", "/api/slips")[1].get("slips", [])
def wait(fn, what, t=8):
    end = time.time() + t
    while time.time() < end:
        v = fn()
        if v: return v
        time.sleep(0.15)
    check(False, "timeout: " + what); return None

dialogs = []          # (type, message, accept?)
answers = {"accept": True}
def on_dialog(d):
    dialogs.append((d.type, d.message))
    if d.type == "prompt": d.accept(answers.get("prompt", ""))
    elif answers["accept"]: d.accept()
    else: d.dismiss()

with sync_playwright() as p:
    ctx = p.firefox.launch().new_context(viewport={"width": 360, "height": 800}, has_touch=True)
    ctx.add_init_script(f"localStorage.setItem('fiq.slipPasscode', {json.dumps(a.pw)});")
    pg = ctx.new_page(); pg.on("dialog", on_dialog)
    errors = []; pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(a.url + "/"); pg.wait_for_selector(".pick", state="attached", timeout=15000); time.sleep(1.0)
    pg.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = true)"); time.sleep(0.4)
    PROPS = "() => [...document.querySelectorAll('.pick:not([disabled])')].filter(e => !e.classList.contains('t-game'))"
    def tap(n): pg.evaluate(f"n => ({PROPS})()[n].click()", n); time.sleep(0.25)   # player props only (game bets on the sample slate conflict)
    def panel():
        if not pg.locator("#slip").evaluate("e => e.classList.contains('open')"): pg.locator("#slipToggle").click(); time.sleep(0.3)
    def card(name): return pg.locator("#qsList .qs", has=pg.locator(".qs-name", has_text=name)).first
    def expand(name):
        panel(); c = card(name)
        if not c.evaluate("e => e.classList.contains('open')"): c.locator(".qs-tog").click(); time.sleep(0.25)
    def sync(): pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); time.sleep(1.0)
    def toast(): return pg.locator("#toast").inner_text() if pg.locator("#toast").is_visible() else ""

    wait(lambda: "Saved for all your devices" in pg.locator("#queueState").inner_text(), "first sync")
    for i in (0, 1, 2): tap(i)
    wait(lambda: srv("Slip 1") and len(srv("Slip 1")["legs"]) == 3, "Slip 1 saved")
    pg.locator("#addToNew").evaluate("e => e.click()"); time.sleep(0.3)
    for i in (2, 3, 4): tap(i)
    wait(lambda: srv("Slip 2") and len(srv("Slip 2")["legs"]) == 3, "Slip 2 saved")
    pg.locator("#addToNew").evaluate("e => e.click()"); time.sleep(0.3)
    tap(5)
    wait(lambda: srv("Slip 3") and len(srv("Slip 3")["legs"]) == 1, "Slip 3 saved")
    panel()

    # ---- row: no more "Add here"; Submit shows the stake; active slip keeps its highlight; "Adding picks to" stays
    check(pg.locator("#qsList .qs-add", has_text="Add here").count() == 0 and pg.locator("#qsList .qs-add", has_text="Adding here").count() == 0, "row 'Add here' / 'Adding here' is gone")
    check(card("Slip 1").locator(".qs-qsend").inner_text().strip() == "Submit $0.50", "row Submit shows the slip stake (default $0.50): " + card("Slip 1").locator(".qs-qsend").inner_text().strip())
    check(pg.locator("#qsList .qs.active").count() == 1 and pg.locator("#addToSel").count() == 1, "active slip keeps its highlight; 'Adding picks to' dropdown stays")

    # ---- row PAPER/LIVE toggle does not expand the slip
    c1 = card("Slip 1"); was_open = c1.evaluate("e => e.classList.contains('open')")
    box = c1.locator(".qtag-btn").bounding_box()
    check(box["height"] >= 36 and box["width"] >= 36, f"PAPER tag tap target {round(box['width'])}x{round(box['height'])} >= 36px")
    c1.locator(".qtag-btn").click(); time.sleep(0.3)
    check(card("Slip 1").evaluate("e => e.classList.contains('open')") == was_open, "tapping the PAPER tag does not expand/collapse the slip")
    wait(lambda: srv("Slip 1")["paper"] is False, "LIVE saved")
    check(srv("Slip 1")["paper"] is False and card("Slip 1").locator(".qtag-btn").inner_text().strip() == "LIVE", "tag toggled PAPER -> LIVE and saved on the server")
    check(card("Slip 1").locator(".qs-qsend").inner_text().strip() == "Submit LIVE $0.50", "LIVE slip's quick Submit reads 'Submit LIVE $0.50'")
    check("live" in (card("Slip 1").locator(".qs-qsend").get_attribute("class") or ""), "LIVE quick Submit is styled red (live)")
    pg.screenshot(path=f"{a.out}/01-phone360-rows.png")

    # ---- LIVE quick Submit asks for confirmation; cancel sends nothing
    n0 = len(intake()); dialogs.clear(); answers["accept"] = False
    card("Slip 1").locator(".qs-qsend").click(); time.sleep(0.8)
    check(any(t == "confirm" and "LIVE" in m for t, m in dialogs), f"LIVE quick Submit shows the LIVE confirmation prompt: {[m[:60] for _, m in dialogs]}")
    check(len(intake()) == n0 and srv("Slip 1")["status"] == "open", "cancelling the LIVE prompt sends nothing")
    answers["accept"] = True
    card("Slip 1").locator(".qtag-btn").click(); wait(lambda: srv("Slip 1")["paper"] is True, "back to paper")
    check(card("Slip 1").locator(".qtag-btn").inner_text().strip() == "PAPER", "tag toggled LIVE -> PAPER")

    # ---- refused quick Submit shows the blocker as a toast (1-leg combo)
    card("Slip 3").locator(".qs-qsend").click(); time.sleep(0.4)
    check("combo needs at least 2 legs" in toast(), "quick Submit on a 1-leg combo is refused with the reason as a toast: " + toast())

    # ---- expanded slip: action bar at the TOP, above the legs
    expand("Slip 2")
    c2 = card("Slip 2")
    labels = c2.locator(".qtop button").all_inner_texts()
    check(labels == ["Rename", "Duplicate", "Copy into…", "Merge into…", "Delete"], f"top action bar buttons: {labels}")
    top_y = c2.locator(".qtop").bounding_box()["y"]; legs_y = c2.locator(".qlegs").bounding_box()["y"]
    stake_y = c2.locator(".qstake-row").bounding_box()["y"]
    check(top_y < legs_y and stake_y < legs_y and c2.locator(".qctl").bounding_box()["y"] < legs_y, "actions, mode/paper-live and stake sit above the legs")
    check(c2.locator(".qacts .qsend").count() == 1, "the full Send button stays at the bottom")
    pg.screenshot(path=f"{a.out}/02-phone360-expanded-top-bar.png")

    # ---- make Slip 2 LIVE $5 so we can see the target keeps its mode/stake
    c2.locator(".qseg button", has_text="Live").click(); time.sleep(0.2)
    c2.locator(".qchip", has_text="$5").first.click()
    wait(lambda: srv("Slip 2")["paper"] is False and srv("Slip 2")["stake_usd"] == 5, "Slip 2 LIVE $5 saved")

    # ---- Copy into: Slip 1 -> Slip 2 (Slip 2 is LIVE: confirm warns), source kept
    expand("Slip 1"); card("Slip 1").locator(".qtop button", has_text="Copy into…").click(); time.sleep(0.3)
    pk = card("Slip 1").locator(".qinto")
    check(pk.count() == 1 and pk.locator(".qchip.into").count() == 2, "Copy into… lists the other open slips")
    check("⚠" in pk.locator(".qchip.into", has_text="Slip 2").inner_text(), "paper -> LIVE target is flagged in the picker")
    pg.screenshot(path=f"{a.out}/03-phone360-copy-into-picker.png")
    dialogs.clear()
    s2_before = {l["line_id"]: (l["side"], l["threshold"]) for l in srv("Slip 2")["legs"]}
    s1_ids = [l["line_id"] for l in srv("Slip 1")["legs"]]
    pk.locator(".qchip.into", has_text="Slip 2").click(); time.sleep(0.8)
    check(any("LIVE" in m for _, m in dialogs), "copying a paper slip into a LIVE slip asks with a LIVE warning")
    exp_added = len([x for x in s1_ids if x not in s2_before])
    wait(lambda: len(srv("Slip 2")["legs"]) == 3 + exp_added, "copy into saved")
    check(srv("Slip 1") is not None and len(srv("Slip 1")["legs"]) == 3, "Copy into keeps the source slip")
    s2 = srv("Slip 2")
    check(all((l["side"], l["threshold"]) == s2_before[l["line_id"]] for l in s2["legs"] if l["line_id"] in s2_before), "target keeps its own legs (duplicates skipped)")
    check(s2["paper"] is False and s2["stake_usd"] == 5, "target keeps its LIVE mode and $5 stake")
    check("added to Slip 2" in toast(), "toast shows the counts: " + toast())

    # ---- Merge into: Slip 3 -> Slip 2, confirmation names the deletion, source deleted
    expand("Slip 3"); card("Slip 3").locator(".qtop button", has_text="Merge into…").click(); time.sleep(0.3)
    dialogs.clear(); answers["accept"] = False
    card("Slip 3").locator(".qinto .qchip.into", has_text="Slip 2").click(); time.sleep(0.6)
    check(any('Merge "Slip 3" into "Slip 2"? "Slip 3" will be deleted.' in m for _, m in dialogs), f"merge asks 'Merge Slip 3 into Slip 2? Slip 3 will be deleted.': {[m[:70] for _, m in dialogs]}")
    check(srv("Slip 3") is not None, "cancelling the merge changes nothing")
    answers["accept"] = True
    before = len(srv("Slip 2")["legs"]); s3 = [l["line_id"] for l in srv("Slip 3")["legs"]]; have = {l["line_id"] for l in srv("Slip 2")["legs"]}
    card("Slip 3").locator(".qinto .qchip.into", has_text="Slip 2").click()
    wait(lambda: srv("Slip 3") is None, "merge saved")
    check(srv("Slip 3") is None and len(srv("Slip 2")["legs"]) == before + len([x for x in s3 if x not in have]), "Merge into copies the legs and deletes the source")
    sync()
    check(pg.locator("#qsList .qs-name", has_text="Slip 3").count() == 0, "merged source is gone from the list")

    # ---- long slip name readable at 360px
    pg.evaluate("""() => { const s = B.slips.find(x => x.name === 'Slip 1'); s.name = 'High chance · all games · Sunday'; renderSlip({ force: true }); }""")
    nm = card("High chance").locator(".qs-name")
    check(nm.evaluate("e => e.scrollWidth <= e.clientWidth + 1 || getComputedStyle(e).webkitLineClamp === '2'"), "long slip name is not cut off on one line at 360px")
    check(nm.bounding_box()["width"] >= 80, f"slip name gets {round(nm.bounding_box()['width'])}px width at 360px")
    pg.screenshot(path=f"{a.out}/04-phone360-long-name.png")
    pg.evaluate("""() => { const s = B.slips.find(x => x.name.startsWith('High chance')); s.name = 'Slip 1'; renderSlip({ force: true }); }""")

    # ---- paper quick Submit sends once through the unchanged intake, slip moves to Sent, Sent tag is read-only
    n0 = len(intake()); dialogs.clear()
    card("Slip 1").locator(".qs-qsend").click()
    wait(lambda: (srv("Slip 1") or {}).get("status") == "sent", "quick submit settled"); time.sleep(1.0)
    got = intake()
    check(len(got) == n0 + 1 and got[0]["paper"] is True and got[0]["stake_usd"] == 0.5, f"paper quick Submit stored exactly one slip via /api/slips (paper, $0.50): +{len(got) - n0}")
    check(not any(t == "confirm" for t, _ in dialogs), "paper quick Submit asks no confirmation")
    sync()
    if not pg.locator("#sentBox").evaluate("e => e.open"): pg.locator("#sentBox > summary").click(); time.sleep(0.3)
    sc = pg.locator("#sentList .qs").first
    check(sc.locator("button.qs-tag").count() == 0 and sc.locator(".qs-qsend").count() == 0, "Sent slip: PAPER/LIVE tag is read-only and there is no quick Submit")
    pg.screenshot(path=f"{a.out}/05-phone360-sent.png")
    check(not errors, "no page errors: " + str(errors)[:200])

print("\n%d FAILED" % len(errs) if errs else "\nall slip UX browser checks passed")
raise SystemExit(1 if errs else 0)
