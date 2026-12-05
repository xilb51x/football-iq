#!/usr/bin/env python3
"""Browser test for the multi-slip Queued slips page (Playwright). Needs tests/queued_slip_harness.mts running (real functions, local Blobs, preview mode).
  npx tsx tests/queued_slip_harness.mts 4180 /tmp/qs-blobs &      then
  /workspace/.pwenv/bin/python tests/queued_slip_ui.py --url http://127.0.0.1:4180 --blobs-ctx <ctx from the READY line> --out /tmp/qs-shots
Proves: several slips on one phone, shared with the desktop; rename, add-to-active, move/copy a leg; a bot pre-load by slip name;
flagged legs block Send; Send goes through the unchanged /api/slips exactly once per slip even with two devices tapping at once; a sent slip
moves to a read-only Sent section; nothing real is placed (preview store, bot never kicked)."""
import argparse, json, os, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:4180"); ap.add_argument("--blobs-ctx", required=True); ap.add_argument("--out", required=True)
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
def srv(name):
    for s in book()["slips"]:
        if s["name"] == name: return s
    return None
def wait(fn, what, t=8):
    end = time.time() + t
    while time.time() < end:
        v = fn()
        if v: return v
        time.sleep(0.15)
    check(False, "timeout: " + what); return None

class Dlg:        # prompt() answers, confirm() accepts
    def __init__(self): self.answer = ""
def new_page(p, w, h, passcode=True):
    ctx = p.firefox.launch().new_context(viewport={"width": w, "height": h}, has_touch=(w < 600))
    if passcode: ctx.add_init_script(f"localStorage.setItem('fiq.slipPasscode', {json.dumps(a.pw)});")
    pg = ctx.new_page(); pg.dlg = Dlg()
    pg.on("dialog", lambda d: d.accept(pg.dlg.answer) if d.type == "prompt" else d.accept())
    errors = []; pg.on("pageerror", lambda e: errors.append(str(e))); pg.errors = errors
    pg.goto(a.url + "/"); pg.wait_for_selector(".pick:not([disabled])", timeout=15000); time.sleep(0.6); return pg
def sync_now(pg):
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); time.sleep(0.9)
def tap(pg, n): pg.locator(".pick:not([disabled])").nth(n).evaluate("e => e.click()")
def cards(pg): return pg.locator("#qsList .qs").count()
def card(pg, name): return pg.locator("#qsList .qs", has=pg.locator(".qs-name", has_text=name)).first
def nlegs(pg, name): return card(pg, name).locator(".qleg").count()
def open_panel(pg):
    if pg.viewport_size["width"] < 1000 and not pg.locator("#slip").evaluate("e=>e.classList.contains('open')"): pg.locator("#slipToggle").click(); time.sleep(0.3)
def expand(pg, name):
    open_panel(pg)
    c = card(pg, name)
    if not c.evaluate("e=>e.classList.contains('open')"): c.locator(".qs-tog").click(); time.sleep(0.2)

with sync_playwright() as p:
    ph = new_page(p, 390, 844)
    wait(lambda: "Saved for all your devices" in ph.locator("#queueState").inner_text(), "phone first sync")
    # ---- slip 1 by tapping (a slip is created automatically), slip 2 via + New
    for i in (0, 9, 20): tap(ph, i)
    wait(lambda: (srv("Slip 1") or {}).get("legs") and len(srv("Slip 1")["legs"]) == 3, "3 taps saved to Slip 1")
    check(len(book()["slips"]) == 1 and srv("Slip 1")["updated_by"] == "page", "first tap created 'Slip 1' on the server with 3 legs")
    ph.locator("#addToNew").evaluate("e => e.click()")
    for i in (30, 40): tap(ph, i)
    wait(lambda: (srv("Slip 2") or {}).get("legs") and len(srv("Slip 2")["legs"]) == 2, "2 taps saved to Slip 2")
    check(len(book()["slips"]) == 2 and len(srv("Slip 1")["legs"]) == 3, "second slip created; first slip untouched (3 legs / 2 legs)")
    check(ph.locator("#addToSel").evaluate("e => e.selectedOptions[0].textContent").startswith("Slip 2"), "the 'Adding picks to' selector follows the new slip")
    chips = ph.locator(".pick .ins").all_inner_texts()
    check("1" in chips and "2" in chips, f"picked buttons show which slip holds them (tags {sorted(set(chips))})")
    open_panel(ph); ph.screenshot(path=f"{a.out}/01-phone-two-slips.png")

    # ---- desktop sees both; renames Slip 2; edits different slips at once without losing anything
    dk = new_page(p, 1280, 900)
    wait(lambda: cards(dk) == 2, "desktop shows both slips"); check(cards(dk) == 2, "desktop sees both slips the phone made")
    dk.dlg.answer = "Late games"; expand(dk, "Slip 2"); card(dk, "Slip 2").locator("button", has_text="Rename").click()
    wait(lambda: srv("Late games"), "rename saved"); check(srv("Late games") is not None and srv("Slip 2") is None, "rename saved server-side")
    tap(ph, 50)                                         # phone adds a leg to the active slip while the desktop renamed it
    wait(lambda: len((srv("Late games") or srv("Slip 2") or {}).get("legs", [])) >= 3, "phone edit saved")
    sync_now(ph); sync_now(dk)
    names = [s["name"] for s in book()["slips"]]
    check("Late games" in names and nlegs(dk, "Late games") == 3, f"edits from both devices kept: {names}, desktop shows 3 legs in 'Late games'")
    check(card(ph, "Late games").count() == 1, "phone shows the new name")

    # ---- move / copy a leg between slips on the phone
    expand(ph, "Slip 1"); first = card(ph, "Slip 1").locator(".qleg .qmv").first; first.click()
    ph.screenshot(path=f"{a.out}/02-phone-move-menu.png")
    card(ph, "Slip 1").locator(".qmenu .qchip", has_text="Late games").first.click()          # first row = Move to
    wait(lambda: len(srv("Slip 1")["legs"]) == 2 and len(srv("Late games")["legs"]) == 4, "move saved")
    check(len(srv("Slip 1")["legs"]) == 2 and len(srv("Late games")["legs"]) == 4, "moved a leg: Slip 1 has 2, Late games has 4")
    expand(ph, "Slip 1"); card(ph, "Slip 1").locator(".qleg .qmv").first.click()
    card(ph, "Slip 1").locator(".qmenu-row").nth(1).locator(".qchip.new").click()             # Copy to + new slip
    wait(lambda: len(book()["slips"]) == 3, "copy to a new slip saved")
    s3 = [s for s in book()["slips"] if s["name"] not in ("Slip 1", "Late games")][0]
    check(len(srv("Slip 1")["legs"]) == 2 and len(s3["legs"]) == 1, f"copied a leg into a brand-new slip '{s3['name']}' (original keeps it)")

    # ---- bot pre-load by slip name (existing slip is replaced, new name makes a new slip)
    spec = {"by": "Grok Bot", "slips": [
        {"slip": "Sunday early", "paper": True, "stake_usd": 10, "mode": "combo", "loaded_note": "4 legs from the Sunday model",
         "legs": [{"player": "Sample AAA QB", "stat": "pass yds", "side": "over", "threshold": 300}, {"player": "Sample AAA WR1", "stat": "rec yds", "side": "over", "threshold": 60},
                  {"player": "Sample BBB RB", "stat": "anytime TD"}, {"stat": "game winner", "team": "DDD"}]},
        {"slip": "Late games", "paper": True, "stake_usd": 5, "mode": "combo", "loaded_note": "swapped to 2 legs",
         "legs": [{"player": "Sample AAA QB", "stat": "pass yds", "side": "over", "threshold": 300}, {"player": "Sample AAA WR1", "stat": "rec yds", "side": "over", "threshold": 60}]}]}
    open("/tmp/qs-spec.json", "w").write(json.dumps(spec))
    env = dict(os.environ, NETLIFY_BLOBS_CONTEXT=a.blobs_ctx)
    out = subprocess.run(["node", "scripts/load_queued_slip.mjs", "/tmp/qs-spec.json", "--preview"], env=env, capture_output=True, text=True)
    check(out.returncode == 0, "loader runs for two named slips: " + (out.stdout.strip().replace("\n", " | ")[:200] or out.stderr[:200]))
    sync_now(ph); wait(lambda: cards(ph) == 4, "phone shows the pre-loaded slip")
    check(cards(ph) == 4 and srv("Sunday early") and len(srv("Late games")["legs"]) == 2, "loader made 'Sunday early' and replaced 'Late games' (4 slips now)")
    expand(ph, "Sunday early"); check("Pre-loaded" in card(ph, "Sunday early").inner_text(), "pre-loaded slip shows the bot's note")
    ph.screenshot(path=f"{a.out}/03-phone-expanded-preloaded.png")
    ph.evaluate("document.querySelector('.qs-tog[aria-expanded=true]') && 0")

    # ---- flagged leg: a leg that left the slate blocks Send and says why
    ph.evaluate("""() => { const sl = B.slips.find(s => s.name === 'Sunday early'); const id = sl.legs[0].line_id; S.lines.delete(id); renderSlip({ board: true, force: true }); }""")
    expand(ph, "Sunday early")
    c = card(ph, "Sunday early")
    check(c.locator(".qflag.gone").count() == 1 and c.locator(".qsend").is_disabled(), "a leg missing from the slate is flagged and Send is disabled")
    ph.screenshot(path=f"{a.out}/04-phone-flagged-leg.png")
    ph.reload(); ph.wait_for_selector(".pick:not([disabled])"); time.sleep(1.5)

    # ---- Send 'Sunday early' from both devices at once: exactly one slip, and it moves to Sent (read-only)
    sync_now(dk); expand(ph, "Sunday early"); expand(dk, "Sunday early")
    pre = len(api("GET", "/api/slips")[1]["slips"])
    ph.locator("#qsList .qs", has=ph.locator(".qs-name", has_text="Sunday early")).locator(".qsend").click()
    dk.locator("#qsList .qs", has=dk.locator(".qs-name", has_text="Sunday early")).locator(".qsend").click()
    wait(lambda: (srv("Sunday early") or {}).get("status") == "sent", "send settled")
    time.sleep(1.5)
    slips = api("GET", "/api/slips")[1]["slips"]
    check(len(slips) == pre + 1, f"two devices tapped Send at once -> exactly one slip stored ({len(slips) - pre} new)")
    sv = srv("Sunday early")
    check(sv["status"] == "sent" and sv["sent"]["legs"] == 4 and len(sv["legs"]) == 4, "slip is 'sent' on the server with its 4 legs kept")
    check(slips[0]["status"] == "received" and slips[0]["paper"] is True, "it arrived through the unchanged /api/slips as a paper slip")
    sync_now(ph); sync_now(dk)
    check(not card(ph, "Late games").locator(".qs-name").count() == 0 and ph.locator("#qsList .qs-name", has_text="Sunday early").count() == 0, "Sunday early left the open list; the other slips stay")
    ph.locator("#sentBox > summary").click(); time.sleep(0.3)
    sc = ph.locator("#sentList .qs").first; sc.locator(".qs-tog").click(); time.sleep(0.3)
    check(sc.locator(".qx").count() == 0 and sc.locator(".qsend").count() == 0 and "Sent" in sc.inner_text(), "Sent section shows the slip read-only (no remove, no send), with its sent time")
    ph.screenshot(path=f"{a.out}/05-phone-sent-section.png")

    # ---- delete on desktop reaches the phone
    expand(dk, "Late games"); card(dk, "Late games").locator("button", has_text="Delete").click()
    wait(lambda: srv("Late games") is None, "delete saved"); sync_now(ph)
    check(ph.locator("#qsList .qs-name", has_text="Late games").count() == 0, "deleting on the desktop removes it from the phone")
    check(not ph.errors and not dk.errors, "no page errors: " + str(ph.errors + dk.errors)[:200])

    # ---- no passcode: slips still work on this device, says so
    nopw = new_page(p, 390, 844, passcode=False)
    nopw.locator(".pick:not([disabled])").nth(2).evaluate("e => e.click()"); open_panel(nopw); time.sleep(0.3)
    check(cards(nopw) == 1 and "this device only" in nopw.locator("#queueState").inner_text() and nopw.locator("#queueSync").is_visible(), "no passcode: slips work, 'Saved on this device only' + Sync offered")

print("\n%d FAILED" % len(errs) if errs else "\nall queued-slip browser checks passed")
sys.exit(1 if errs else 0)
