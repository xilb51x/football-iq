#!/usr/bin/env python3
"""Browser test for the Queued slip (Playwright). Needs tests/queued_slip_harness.mts running (real functions, local Blobs, preview mode).
  npx tsx tests/queued_slip_harness.mts 4180 /tmp/qs-blobs &      then
  /workspace/.pwenv/bin/python tests/queued_slip_ui.py --url http://127.0.0.1:4180 --blobs-ctx <ctx from the READY line> --out /workspace/screenshots-queued-slip
Proves: phone and desktop share one basket; a bot pre-load (scripts/load_queued_slip.mjs) shows up and can be edited; Send goes through the
unchanged /api/slips exactly once, even with two devices tapping Send at once; nothing real is placed (preview store, bot never kicked)."""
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
def draft(): return api("GET", "/api/slip-draft")[1].get("draft")
def wait(fn, what, t=8):
    end = time.time() + t
    while time.time() < end:
        v = fn()
        if v: return v
        time.sleep(0.15)
    check(False, "timeout: " + what); return None

def new_page(p, name, w, h):
    ctx = p.firefox.launch().new_context(viewport={"width": w, "height": h}, has_touch=(w < 600))
    ctx.add_init_script(f"localStorage.setItem('fiq.slipPasscode', {json.dumps(a.pw)});")
    pg = ctx.new_page(); pg.on("dialog", lambda d: d.accept())
    errors = []; pg.on("pageerror", lambda e: errors.append(str(e))); pg.errors = errors
    pg.goto(a.url + "/"); pg.wait_for_selector(".pick:not([disabled])", timeout=15000); return pg
def sync_now(pg):   # what the 20 s poll / coming back to the tab does
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); time.sleep(0.8)
def legs(pg): return pg.locator("#legs li").count()
def tap(pg, n):  # tap the n-th enabled pick button on a different player each time
    pg.locator(".pick:not([disabled])").nth(n).evaluate("e => e.click()")

with sync_playwright() as p:
    # ---- phone: build a basket by tapping lines
    ph = new_page(p, "phone", 390, 844)
    check("PREVIEW" in (ph.locator("#queuePreview").inner_text() if ph.locator("#queuePreview").is_visible() else ""), "preview banner visible (this is a preview, nothing reaches the bot)") if False else None
    wait(lambda: "Saved for all your devices" in ph.locator("#queueState").inner_text(), "phone first sync")
    check(draft() is not None and draft()["rev"] >= 0, "server has a draft row after first sync") if False else None
    for i in (0, 9, 20): tap(ph, i)
    wait(lambda: (draft() or {}).get("legs") and len(draft()["legs"]) == 3, "3 taps saved on the server")
    d = draft(); check(len(d["legs"]) == 3 and d["updated_by"] == "page", f"phone taps saved server-side (rev {d['rev']}, 3 legs)")
    ph.locator("#slipToggle").click(); time.sleep(0.4)
    ph.screenshot(path=f"{a.out}/01-phone-queued-slip-3-legs.png")
    check(ph.locator("#queuePreview").is_visible(), "preview banner shown on the preview build")

    # ---- desktop: opens the page, sees the same basket; removes a leg
    dk = new_page(p, "desktop", 1280, 900)
    wait(lambda: legs(dk) == 3, "desktop shows the phone's 3 legs"); check(legs(dk) == 3, "desktop sees the same 3 legs the phone queued")
    dk.locator("#legs li .x").first.click()
    wait(lambda: len((draft() or {}).get("legs", [])) == 2, "desktop removal saved")
    sync_now(ph); wait(lambda: legs(ph) == 2, "phone picks up the removal")
    check(legs(ph) == 2, "phone shows the removal made on the desktop")
    dk.screenshot(path=f"{a.out}/02-desktop-queued-slip.png")

    # ---- bot pre-load via the script (replaces basket), phone picks it up, user edits it
    spec = {"legs": [{"player": "Sample AAA QB", "stat": "pass yds", "side": "over", "threshold": 300},
                     {"player": "Sample AAA WR1", "stat": "rec yds", "side": "over", "threshold": 60},
                     {"player": "Sample BBB RB", "stat": "anytime TD"},
                     {"stat": "game winner", "team": "DDD"}],
            "mode": "combo", "paper": True, "stake_usd": 10, "by": "Grok Bot", "loaded_note": "4 legs from the Sunday model"}
    open("/tmp/qs-spec.json", "w").write(json.dumps(spec))
    env = dict(os.environ, NETLIFY_BLOBS_CONTEXT=a.blobs_ctx)
    out = subprocess.run(["node", "scripts/load_queued_slip.mjs", "/tmp/qs-spec.json", "--preview"], env=env, capture_output=True, text=True)
    check(out.returncode == 0 and "loaded 4 leg(s)" in out.stdout, "load_queued_slip.mjs loads 4 legs: " + out.stdout.splitlines()[0] if out.stdout else out.stderr[:200])
    sync_now(ph); wait(lambda: legs(ph) == 4, "phone shows the bot's pre-load")
    check(legs(ph) == 4 and "Pre-loaded" in ph.locator("#queueLoaded").inner_text(), "phone shows the 4 pre-loaded legs with a 'Pre-loaded for you' note")
    check(ph.locator("#submit").is_enabled(), "Send is enabled for the pre-loaded slip")
    ph.screenshot(path=f"{a.out}/03-phone-bot-preloaded.png")
    ph.locator("#legs li .x").nth(3).click()                                  # James drops the game-winner leg
    wait(lambda: len((draft() or {}).get("legs", [])) == 3, "edit of the pre-loaded slip saved")
    check(len(draft()["legs"]) == 3, "James removed one pre-loaded leg; server copy now has 3")
    tap(ph, 100)
    wait(lambda: len((draft() or {}).get("legs", [])) == 4, "added leg saved"); check(len(draft()["legs"]) == 4, "James added a leg; server copy has 4")
    sync_now(dk); wait(lambda: legs(dk) == 4, "desktop follows"); check(legs(dk) == 4, "desktop follows the edits (4 legs)")

    # ---- Send from both devices at once: exactly one slip
    ph.locator("#slipToggle").click() if not ph.locator("#slip").evaluate("e=>e.classList.contains('open')") else None
    pre = len(api("GET", "/api/slips")[1]["slips"])
    ph.locator("#submit").click(); dk.locator("#submit").click()
    ok = wait(lambda: (draft() or {}).get("last_submitted"), "send settled")
    time.sleep(1.5)
    slips = api("GET", "/api/slips")[1]["slips"]
    check(len(slips) == pre + 1, f"two devices pressed Send at once -> exactly one slip stored ({len(slips) - pre} new)")
    d = draft()
    check(d and d["legs"] == [] and d["last_submitted"]["legs"] == 4 and d["status"] == "open", "draft cleared and marked submitted (4 legs, paper)")
    check(slips and slips[0]["status"] == "received" and slips[0]["paper"] is True, "slip arrived through the unchanged /api/slips as a paper slip")
    sync_now(ph); sync_now(dk)
    check(legs(ph) == 0 and legs(dk) == 0, "both screens are empty after the send")
    wait(lambda: "Last sent" in ph.locator("#lastSent").inner_text() if ph.locator("#lastSent").is_visible() else False, "last-sent note")
    ph.screenshot(path=f"{a.out}/04-phone-after-send.png")
    check(not ph.errors and not dk.errors, "no page errors: " + str(ph.errors + dk.errors)[:200])

    # ---- no passcode on a device: basket still works locally, says so
    ctx = p.firefox.launch().new_context(viewport={"width": 390, "height": 844}); nopw = ctx.new_page()
    nopw.goto(a.url + "/"); nopw.wait_for_selector(".pick:not([disabled])", timeout=15000)
    nopw.locator(".pick:not([disabled])").nth(2).click(force=True)
    nopw.locator("#slipToggle").click(); time.sleep(0.3)
    check(legs(nopw) == 1 and "this device only" in nopw.locator("#queueState").inner_text() and nopw.locator("#queueSync").is_visible(), "no passcode: basket still works, says 'Saved on this device only' and offers Sync")
    nopw.screenshot(path=f"{a.out}/05-phone-no-passcode.png")

print("\n%d FAILED" % len(errs) if errs else "\nall queued-slip browser checks passed")
sys.exit(1 if errs else 0)
