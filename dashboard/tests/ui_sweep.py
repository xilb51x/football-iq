#!/usr/bin/env python3
"""Football IQ dashboard UI sweep (Playwright / headless Chromium).

Loads a dashboard URL, enumerates every button, link, select, checkbox,
radio, tab, filter, summary and text/search/number input, acts on each
one, and records whether anything happened (DOM/state change, network
request, URL change, or console error).

Never submits a real slip: every POST to /api/slips (and any other
slip-intake URL) is intercepted and fulfilled with a stub response.
Never prints secrets (passcodes, tokens, keys).

Usage:
  python dashboard/tests/ui_sweep.py --url https://football-iq-dash-james.netlify.app \\
      --out /tmp/fiq-ui-sweep
  python dashboard/tests/ui_sweep.py --url http://127.0.0.1:4173 --out /tmp/fiq-ui-sweep-after
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

from playwright.sync_api import sync_playwright

DEFAULT_URL = "http://127.0.0.1:4173/"
VIEWPORTS = {
    "desktop": {"width": 1280, "height": 900},
    "mobile": {"width": 390, "height": 844},
}
STUB_POST_BODY = {
    "status": "received",
    "message": "UI sweep stub — nothing was placed",
    "duplicate": False,
    "slip_id": "ui-sweep-stub",
}
# Seed a fake passcode so Send never opens a prompt. Never a real secret.
FAKE_PASS = "ui-sweep-not-a-real-passcode"
POLL_URL_RE = re.compile(r"game-status\.json|/api/slips\?")


def _clip(s, n=160):
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def parse_args():
    p = argparse.ArgumentParser(description=__doc__.split("Usage:")[0].strip())
    p.add_argument("--url", default=DEFAULT_URL, help="Dashboard origin or page URL")
    p.add_argument("--out", required=True, help="Directory for report.json, REPORT.md, screenshots")
    p.add_argument("--viewports", default="desktop,mobile", help="Comma list: desktop,mobile")
    p.add_argument("--timeout-ms", type=int, default=30000)
    p.add_argument("--fail-on", default="dead,broken,blocked",
                   help="Comma list of severities that make the process exit 1")
    return p.parse_args()


# ---------- page helpers ----------

def install_stubs(page, log):
    """Stub /api/slips and abort any other POST so nothing is ever submitted."""

    def on_route(route):
        req = route.request
        url = req.url
        method = req.method
        if method == "POST":
            if "/api/slips" in url:
                log.append({"kind": "stubbed_post", "url": url.split("?")[0], "method": method})
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(STUB_POST_BODY),
                )
                return
            log.append({"kind": "aborted_post", "url": url.split("?")[0], "method": method})
            route.abort()
            return
        if method == "GET" and "/api/slips" in url:
            path = url.split("?")[0]
            if path.rstrip("/").endswith("/api/slips"):
                route.fulfill(status=200, content_type="application/json",
                              body=json.dumps({"slips": []}))
            else:
                route.fulfill(status=200, content_type="application/json",
                              body=json.dumps({"status": "received", "message": "UI sweep stub"}))
            return
        route.continue_()

    page.route("**/*", on_route)
    page.on("dialog", lambda d: d.dismiss())


def attach_observers(page, bucket):
    def on_console(msg):
        typ = msg.type
        text = msg.text
        if typ in ("error", "warning"):
            bucket["console"].append({"type": typ, "text": _clip(text, 300)})

    def on_page_error(err):
        bucket["console"].append({"type": "pageerror", "text": _clip(str(err), 300)})

    def on_request(req):
        if req.method == "POST" and "slip" in req.url.lower():
            bucket["posts"].append(req.url.split("?")[0])
        bucket["requests"].append({"method": req.method, "url": req.url})

    page.on("console", on_console)
    page.on("pageerror", on_page_error)
    page.on("request", on_request)


def wait_ready(page, timeout_ms):
    page.wait_for_function(
        """() => {
          const w = document.getElementById('weekLabel');
          if (!w) return false;
          const t = (w.textContent || '').trim();
          return t && t !== 'Loading slate…';
        }""",
        timeout=timeout_ms,
    )
    page.wait_for_timeout(250)


def seed_storage(page):
    page.add_init_script(
        f"""() => {{
          try {{
            localStorage.removeItem('fiq.slip.v2');
            localStorage.removeItem('fiq.history.v1');
            localStorage.removeItem('fiq.pendingSlip');
            localStorage.setItem('fiq.slipPasscode', {json.dumps(FAKE_PASS)});
          }} catch (e) {{}}
        }}"""
    )


SNAPSHOT_JS = r"""() => {
  const $ = id => document.getElementById(id);
  const txt = id => ($ (id) ? ($ (id).textContent || '').trim() : '');
  const val = id => ($ (id) ? String($ (id).value || '') : '');
  const checked = id => !!( $(id) && $(id).checked );
  const hidden = id => !$(id) || $(id).hidden || $(id).hasAttribute('hidden');
  const games = [...document.querySelectorAll('#board .game')].map(g => ({
    id: g.getAttribute('data-game') || '',
    title: (g.querySelector('h3') ? g.querySelector('h3').textContent : '').trim(),
    players: [...g.querySelectorAll('.player-name b')].map(n => n.textContent.trim()),
    lines: g.querySelectorAll('.line, .game-bets .gb-sec').length,
    picks: g.querySelectorAll('button.pick').length,
  }));
  const selChip = root => {
    const on = document.querySelector(root + ' button.chip.on');
    return on ? on.textContent.trim() : '';
  };
  const board = $('board');
  const body = document.body ? document.body.innerHTML : '';
  const slip = $('slip');
  const hash = s => {
    let h = 2166136261;
    for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
    return (h >>> 0).toString(16);
  };
  return {
    url: location.href,
    week: txt('weekLabel'),
    build: txt('buildLabel'),
    meta: txt('meta'),
    banner: $('banner') && !hidden('banner') ? txt('banner') : '',
    view: hidden('viewBets') ? 'picker' : 'bets',
    game_count: games.length,
    player_count: games.reduce((n, g) => n + g.players.length, 0),
    line_count: games.reduce((n, g) => n + g.lines, 0),
    pick_count: games.reduce((n, g) => n + g.picks, 0),
    empty: !!document.querySelector('#board .empty, #betsList:empty'),
    empty_text: (document.querySelector('#board .empty') || {}).textContent || '',
    first_players: games.slice(0, 2).map(g => g.players.slice(0, 8)),
    game_titles: games.map(g => g.title),
    fGame: selChip('#gameChips'),
    fStat: selChip('#statChips'),
    fSearch: val('fSearch'),
    fOpen: checked('fOpen'),
    fBest: checked('fBest'),
    fStrongNo: checked('fStrongNo'),
    slip_count: txt('slipCount'),
    slip_open: !!(slip && slip.classList.contains('open')),
    slip_mode: (document.querySelector('input[name=mode]:checked') || {}).value || '',
    slip_money: (document.querySelector('input[name=money]:checked') || {}).value || '',
    stake: val('stake'),
    note: val('note'),
    submit_text: txt('submit'),
    submit_disabled: !!( $('submit') && $('submit').disabled ),
    send_block: hidden('sendBlock') ? '' : txt('sendBlock'),
    submit_msg: txt('submitMsg'),
    toast: $('toast') && !hidden('toast') ? txt('toast') : '',
    bets_status: txt('betsStatus'),
    bets_gate: !hidden('betsGate'),
    bets_gate_msg: hidden('betsGateMsg') ? '' : txt('betsGateMsg'),
    bets_cards: document.querySelectorAll('#betsList .bet').length,
    history_open: !!( $('historyBox') && $('historyBox').open ),
    history_hidden: hidden('historyBox'),
    history_items: document.querySelectorAll('#history li').length,
    legs: document.querySelectorAll('#legs li').length,
    body_hash: hash(body),
  };
}"""


def snapshot(page):
    return page.evaluate(SNAPSHOT_JS)


def state_diff(before, after):
    keys = [k for k in after.keys() if k != "body_hash"]
    changed = {k: {"from": before.get(k), "to": after.get(k)} for k in keys if before.get(k) != after.get(k)}
    if before.get("body_hash") != after.get("body_hash") and not changed:
        changed["_dom"] = {"from": before.get("body_hash"), "to": after.get("body_hash")}
    return changed


def nonpoll_requests(reqs, t0_len):
    out = []
    for r in reqs[t0_len:]:
        url = r["url"]
        if POLL_URL_RE.search(url):
            continue
        # ignore the original document and static assets re-fetched by us
        if r["method"] in ("GET", "HEAD") and re.search(r"\.(css|js|png|jpg|svg|ico|woff2?)(\?|$)", url):
            continue
        out.append(r)
    return out


# ---------- inventory ----------

INVENTORY_JS = r"""() => {
  const sel = 'button, a[href], select, summary, input[type=checkbox], input[type=radio], input[type=search], input[type=text], input[type=number], input[type=password], [role=tab], [role=button]';
  const nodes = [...document.querySelectorAll(sel)];
  const seen = new Set();
  const items = [];
  const visible = el => {
    const st = getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden' || Number(st.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return false;
    // hidden attribute on self or ancestor
    if (el.closest('[hidden]')) return false;
    return true;
  };
  const hit = el => {
    const r = el.getBoundingClientRect();
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    const top = document.elementFromPoint(x, y);
    if (!top) return { in_view: false, blocked: false, blocker: null };
    const in_view = x >= 0 && y >= 0 && x <= innerWidth && y <= innerHeight;
    const ok = el === top || el.contains(top) || (top && top.closest && (top.closest('label') === el.closest('label') && el.closest('label')));
    let blocker = null;
    if (!ok && top) {
      blocker = (top.id ? '#' + top.id : '') + (top.className && typeof top.className === 'string' ? '.' + top.className.trim().split(/\s+/).slice(0,3).join('.') : '') + ':' + top.tagName.toLowerCase();
    }
    return { in_view, blocked: in_view && !ok, blocker };
  };
  for (const el of nodes) {
    if (seen.has(el)) continue;
    seen.add(el);
    const typ = (el.getAttribute('type') || el.tagName.toLowerCase()).toLowerCase();
    const role = el.getAttribute('role') || '';
    const id = el.id || '';
    const name = el.getAttribute('name') || '';
    const aria = el.getAttribute('aria-label') || '';
    const text = (el.innerText || el.value || el.getAttribute('placeholder') || '').trim().replace(/\s+/g, ' ').slice(0, 120);
    const cls = (el.className && typeof el.className === 'string') ? el.className : '';
    const group = (
      id === 'tabPicker' || id === 'tabBets' || role === 'tab' ? 'tab' :
      el.closest('#gameChips') ? 'game-chip' :
      el.closest('#statChips') ? 'stat-chip' :
      id === 'fSearch' || id === 'fOpen' || id === 'fBest' || id === 'fStrongNo' ? 'filter' :
      el.classList.contains('pick') ? 'pick' :
      el.closest('#slip') ? 'slip' :
      el.closest('#viewBets') ? 'bets' :
      typ === 'radio' ? 'radio' :
      typ === 'checkbox' ? 'checkbox' :
      el.tagName === 'SELECT' ? 'select' :
      el.tagName === 'SUMMARY' ? 'summary' :
      'other'
    );
    const vis = visible(el);
    const h = vis ? hit(el) : { in_view: false, blocked: false, blocker: null };
    items.push({
      group, typ, role, id, name, aria, text, cls: cls.slice(0, 80),
      disabled: !!el.disabled, hidden: !vis,
      in_view: h.in_view, blocked: h.blocked, blocker: h.blocker,
      data_stake: el.getAttribute('data-stake') || '',
      data_line: (el.closest('[data-line]') || {}).getAttribute?.('data-line') || '',
      data_game: (el.closest('[data-game]') || {}).getAttribute?.('data-game') || '',
      href: el.getAttribute('href') || '',
    });
  }
  return items;
}"""


def inventory(page):
    # scroll chips to start so hit-tests at the left edge are fair
    page.evaluate("() => { const a=document.getElementById('gameChips'); const b=document.getElementById('statChips'); if(a) a.scrollLeft=0; if(b) b.scrollLeft=0; }")
    return page.evaluate(INVENTORY_JS)


def locator_for(item):
    """Build a Playwright locator description (used for logging, not stale handles)."""
    if item.get("id"):
        return {"how": "id", "value": item["id"]}
    if item.get("group") in ("game-chip", "stat-chip") and item.get("text"):
        root = "#gameChips" if item["group"] == "game-chip" else "#statChips"
        return {"how": "chip", "value": item["text"], "root": root}
    if item.get("data_stake"):
        return {"how": "css", "value": f"[data-stake='{item['data_stake']}']"}
    if item.get("name") and item["typ"] == "radio":
        # value is in text roughly; use name + nearby span later
        return {"how": "radio", "name": item["name"], "text": item["text"]}
    if item.get("aria"):
        return {"how": "aria", "value": item["aria"]}
    if item.get("cls") and "pick" in item.get("cls", "") and item.get("text"):
        return {"how": "pick", "text": item["text"], "line": item.get("data_line") or "", "game": item.get("data_game") or ""}
    if item["typ"] == "summary":
        return {"how": "css", "value": "details#historyBox > summary"}
    if item.get("text"):
        return {"how": "text-btn", "value": item["text"]}
    return {"how": "unknown", "value": str(item)}


def find_el(page, loc):
    how = loc["how"]
    if how == "id":
        return page.locator(f"#{loc['value']}")
    if how == "chip":
        return page.locator(loc["root"]).get_by_role("button", name=loc["value"], exact=True)
    if how == "css":
        return page.locator(loc["value"]).first
    if how == "radio":
        name = loc["name"]
        text = (loc.get("text") or "").strip()
        if text:
            return page.locator(f"input[name='{name}']").locator("xpath=ancestor::label[1]").filter(has_text=re.compile(rf"^{re.escape(text.split()[0])}"))
        return page.locator(f"input[name='{name}']")
    if how == "aria":
        return page.get_by_label(loc["value"]).first
    if how == "pick":
        loc_sel = page.locator("button.pick")
        if loc.get("line"):
            loc_sel = page.locator(f"[data-line='{loc['line']}'] button.pick")
        return loc_sel.filter(has_text=loc["text"]).first
    if how == "text-btn":
        return page.get_by_role("button", name=loc["value"]).first
    return None


# ---------- actions ----------

def ensure_picker(page):
    if page.locator("#viewPicker").is_hidden():
        page.locator("#tabPicker").click()
        page.wait_for_timeout(150)


def ensure_slip_open(page, viewport):
    if viewport != "mobile":
        return
    slip = page.locator("#slip")
    if "open" not in (slip.get_attribute("class") or ""):
        page.locator("#slipToggle").click()
        page.wait_for_timeout(200)


def ensure_slip_closed(page, viewport):
    if viewport != "mobile":
        return
    slip = page.locator("#slip")
    if "open" in (slip.get_attribute("class") or ""):
        page.locator("#slipToggle").click()
        page.wait_for_timeout(200)


def click_first_enabled_pick(page, side=None, game_bet=False, atd=False):
    """Click one enabled pick button matching optional filters. Returns text or None."""
    info = page.evaluate(
        """({side, gameBet, atd}) => {
          const buttons = [...document.querySelectorAll('button.pick')];
          for (const b of buttons) {
            if (b.disabled) continue;
            if (b.closest('[hidden]')) continue;
            const inGb = !!b.closest('.game-bets');
            const inAtd = !!b.closest('.atd-picks');
            if (gameBet && !inGb) continue;
            if (!gameBet && inGb) continue;
            if (atd && !inAtd) continue;
            if (!atd && inAtd && !gameBet) continue;
            if (side && b.getAttribute('data-side') !== side) continue;
            const r = b.getBoundingClientRect();
            b.scrollIntoView({block:'center', inline:'nearest'});
            return { text: (b.innerText || '').trim().replace(/\\s+/g,' ').slice(0,80),
                     title: b.getAttribute('title') || '' };
          }
          return null;
        }""",
        {"side": side, "gameBet": game_bet, "atd": atd},
    )
    if not info:
        return None
    # re-find and click after scroll
    btn = page.locator("button.pick:not([disabled])")
    if game_bet:
        btn = page.locator(".game-bets button.pick:not([disabled])")
    elif atd:
        btn = page.locator(".atd-picks button.pick:not([disabled])")
    else:
        btn = page.locator(".line button.pick:not([disabled])")
    if side:
        btn = btn.and_(page.locator(f"button.pick[data-side='{side}']"))
    target = btn.first
    if target.count() == 0:
        return None
    # JS click: the sticky header or the mobile slip sheet can intercept a real pointer click.
    target.evaluate("el => el.click()")
    page.wait_for_timeout(250)
    return info


def add_two_legs(page):
    """Add two sendable legs so the slip summary (stake, send, mode) is visible."""
    page.evaluate("() => { const s=document.getElementById('slip'); if (s) s.classList.remove('open'); }")
    page.evaluate(
        """() => {
          try { localStorage.removeItem('fiq.slip.v2'); } catch (e) {}
        }"""
    )
    # clear first if anything is there
    if page.locator("#clearSlip").count():
        ensure_picker(page)
        # clear is in the slip body
        page.evaluate("() => { const b=document.getElementById('clearSlip'); if(b) b.click(); }")
        page.wait_for_timeout(150)
    added = []
    # prefer player Over then a different player Under, else game bets
    for kwargs in (
        {"side": "over", "game_bet": False, "atd": False},
        {"side": "under", "game_bet": False, "atd": False},
        {"side": "over", "game_bet": True, "atd": False},
        {"side": "under", "game_bet": True, "atd": False},
    ):
        if len(added) >= 2:
            break
        info = click_first_enabled_pick(page, **kwargs)
        if info:
            added.append(info)
        # if we added the same line twice it toggles off — check count
        snap = snapshot(page)
        if int(snap.get("legs") or 0) < len(added):
            # last click toggled off; ignore it
            added = added[:-1]
    return added


def act_and_record(page, name, action, bucket, settle_ms=300):
    before = snapshot(page)
    t0 = len(bucket["requests"])
    c0 = len(bucket["console"])
    err = None
    try:
        action()
        page.wait_for_timeout(settle_ms)
    except Exception as e:
        err = f"{type(e).__name__}: {e}"
    after = snapshot(page)
    changed = state_diff(before, after)
    new_reqs = nonpoll_requests(bucket["requests"], t0)
    new_console = bucket["console"][c0:]
    errors = [c for c in new_console if c["type"] in ("error", "pageerror")]
    url_changed = before.get("url") != after.get("url")
    effect = bool(changed or new_reqs or url_changed or errors or err)
    return {
        "name": name,
        "effect": effect,
        "changed": changed,
        "requests": [{"method": r["method"], "url": r["url"].split("?")[0]} for r in new_reqs[:8]],
        "console": new_console,
        "url_changed": url_changed,
        "error": err,
        "before_view": before.get("view"),
        "after": {k: after.get(k) for k in ("view", "game_count", "player_count", "slip_count", "fGame", "fStat",
                                            "fOpen", "fBest", "fStrongNo", "fSearch", "toast", "submit_msg",
                                            "bets_gate", "bets_status", "empty_text", "stake", "slip_mode",
                                            "slip_money", "slip_open", "submit_disabled")},
    }



SEMANTIC_JS = r"""() => {
  const issues = [];
  const text = el => (el.innerText || '').replace(/\s+/g, ' ').trim();
  const overlaps = (a, b) => !(a.right < b.left || a.left > b.right || a.bottom < b.top || a.top > b.bottom);
  // Game winner buttons must not be labeled OVER, and the two sides must not share the same 37% tail.
  for (const sec of document.querySelectorAll('.game-bets .gb-sec')) {
    const title = (sec.querySelector('.stat') || {}).textContent || '';
    const btns = [...sec.querySelectorAll('button.pick')];
    if (/Game winner/i.test(title)) {
      for (const b of btns) {
        if (/\bOVER\b/i.test(text(b))) issues.push({kind:'winner_labeled_over', text: text(b).slice(0,80)});
      }
      const pcts = btns.map(b => { const m = text(b).match(/(\d+)%/); return m ? +m[1] : null; });
      if (pcts.length >= 2 && pcts[0] != null && pcts[0] === pcts[1] && pcts[0] <= 40)
        issues.push({kind:'winner_same_low_pct', text: pcts.join(' / ')});
      const sum = pcts.filter(n => n != null);
      if (sum.length === 2 && Math.abs(sum[0] + sum[1] - 100) > 3)
        issues.push({kind:'winner_pct_not_complement', text: pcts.join(' / ')});
    }
    if (/Spread/i.test(title)) {
      if (!/Spread lines near our predicted margin/i.test(title))
        issues.push({kind:'spread_heading', text: title.trim()});
      const overs = btns.filter(b => (b.getAttribute('data-side') || '') === 'over').map(b => {
        const m = text(b).match(/(\d+)%/); return m ? +m[1] : null;
      });
      if (overs.length && overs.every(n => n != null && n <= 5))
        issues.push({kind:'spread_over_all_tiny', text: String(overs.slice(0,6))});
    }
  }
  const strongLab = (document.querySelector('label.check:has(#fStrongNo)') || {}).textContent || '';
  if (strongLab && !/Only show 65%\+ Under\/No picks/.test(strongLab))
    issues.push({kind:'strong_filter_label', text: strongLab.trim()});
  const how = document.querySelector('.legend-box > summary');
  if (!how || !/How to read this/.test(how.textContent || ''))
    issues.push({kind:'missing_legend_toggle', text: how ? how.textContent : 'none'});
  // Stat chips should include the game markets.
  const stats = [...document.querySelectorAll('#statChips button.chip')].map(b => b.textContent.trim());
  for (const need of ['Game winner', 'Spread', 'Total points']) {
    if (stats.length && !stats.includes(need)) issues.push({kind:'missing_stat_chip', text: need});
  }
  // Colors are not side-fixed: non-best (and non-selected) picks share one neutral color;
  // each pair marks exactly one .best when the chances differ.
  const restColors = new Set(), bestColors = new Set();
  for (const b of document.querySelectorAll('button.pick')) {
    if (b.disabled || b.classList.contains('on')) continue;
    const bg = getComputedStyle(b).backgroundColor;
    (b.classList.contains('best') ? bestColors : restColors).add(bg);
  }
  if (restColors.size > 1) issues.push({kind:'side_fixed_colors', text: [...restColors].join(' vs ')});
  for (const row of document.querySelectorAll('.ou-row, .gb-spread-row, .gb-picks, .atd-picks')) {
    const btns = [...row.querySelectorAll(':scope > button.pick')];
    if (btns.length < 2) continue;
    const ps = btns.map(b => Number(b.dataset.p));
    const finite = ps.filter(Number.isFinite);
    if (!finite.length) continue;
    const max = Math.max(...finite);
    const expected = ps.filter(p => p === max).length === 1 ? 1 : 0;
    const got = btns.filter(b => b.classList.contains('best')).length;
    if (got !== expected) issues.push({kind:'best_not_marked', text: text(row).slice(0,80) + ' expected ' + expected + ' got ' + got});
  }
  // Chip rows: on a narrow phone, stat chips are one scrolling row with a visible affordance.
  // On a wide screen they may wrap (no hidden overflow).
  for (const id of ['gameChips','statChips']) {
    const el = document.getElementById(id);
    const wrap = document.getElementById(id + 'Wrap');
    if (!el) continue;
    const st = getComputedStyle(el);
    const overflow = el.scrollWidth - el.clientWidth > 16;
    if (innerWidth <= 600) {
      if (id === 'statChips' && st.flexWrap === 'wrap') issues.push({kind:'stat_chips_wrap_on_mobile', text: id});
      if (overflow) {
        const fade = wrap && wrap.classList.contains('has-overflow');
        const bar = st.scrollbarWidth !== 'none';
        if (!fade && !bar) issues.push({kind:'stat_chips_no_affordance', text: id + ' +' + (el.scrollWidth - el.clientWidth) + 'px'});
      }
    } else if (overflow && st.flexWrap === 'nowrap') {
      issues.push({kind:'chip_overflow', text: id + ' +' + (el.scrollWidth - el.clientWidth) + 'px'});
    }
  }
  if (innerWidth <= 600) {
    const slip = document.getElementById('slip');
    const slipTop = (slip && getComputedStyle(slip).position === 'fixed') ? slip.getBoundingClientRect().top : innerHeight;
    const visiblePick = [...document.querySelectorAll('button.pick')].some(b => {
      const r = b.getBoundingClientRect();
      return r.height > 20 && r.top >= 0 && r.bottom <= slipTop - 2 && r.bottom > r.top;
    });
    if (!visiblePick) issues.push({kind:'no_pick_above_fold', text: '390-class viewport has no pick above the slip bar'});
  }
  // Toast, if visible, must not cover a still-clickable control (ignore items tucked under the sticky header).
  const toast = document.getElementById('toast');
  if (toast && !toast.hidden) {
    const tr = toast.getBoundingClientRect();
    const headerBottom = (document.querySelector('header.top') || {}).getBoundingClientRect?.().bottom || 0;
    const slip = document.getElementById('slip') || document.getElementById('slipToggle');
    if (slip && overlaps(tr, slip.getBoundingClientRect())) issues.push({kind:'toast_covers_slip', text: text(toast)});
    for (const sel of ['button.pick', '#submit', '#slipToggle', '.tab', '#statChips button', '#gameChips button']) {
      for (const b of document.querySelectorAll(sel)) {
        const r = b.getBoundingClientRect();
        if (r.width < 8 || r.height < 8) continue;
        const visible = {top: Math.max(r.top, headerBottom), bottom: r.bottom, left: r.left, right: r.right};
        if (visible.bottom - visible.top < 8) continue;
        if (overlaps(tr, visible)) { issues.push({kind:'toast_covers_control', text: (b.id || text(b)).slice(0,60)}); break; }
      }
    }
  }
  // Netlify badge must not cover the slip handle (mobile) or stake chips.
  const badge = [...document.querySelectorAll('a, iframe, div, span')].find(el => {
    const t = (el.getAttribute('href') || '') + ' ' + (el.textContent || '');
    const st = getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden' || Number(st.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 20 || r.height < 10) return false;
    return /Powered by Netlify/i.test(t) || /netlify\.com/i.test(el.getAttribute('href') || '');
  });
  if (badge) {
    const br = badge.getBoundingClientRect();
    const slip = document.getElementById('slipToggle') || document.getElementById('slip');
    if (slip && overlaps(br, slip.getBoundingClientRect())) issues.push({kind:'badge_covers_slip', text: 'Powered by Netlify'});
  }
  return issues;
}"""


def semantic_audit(page):
    return page.evaluate(SEMANTIC_JS)

# ---------- planned interactions (chrome + representative picks) ----------

def sweep_viewport(page, viewport, out_dir: Path):
    shots = out_dir / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    results = []
    bucket = {"console": [], "requests": [], "posts": []}
    # observers already attached

    def shot(tag):
        path = shots / f"{viewport}-{tag}.png"
        page.screenshot(path=str(path), full_page=False)
        return str(path)

    results.append({"name": f"{viewport}:load", "screenshot": shot("01-load"), "snap": snapshot(page)})
    results.append({"name": f"{viewport}:semantic audit (load)", "semantic": semantic_audit(page)})

    # --- inventory (before interactions, picker view) ---
    ensure_picker(page)
    inv = inventory(page)
    # scroll every overflow chip into view and re-hit-test
    overflow = []
    for item in inv:
        if item["group"] in ("game-chip", "stat-chip") and item["hidden"] is False and not item["in_view"]:
            overflow.append(item["text"])
    # Hit-test chips after scrolling each into view
    chip_hits = page.evaluate(
        """() => {
          const out = [];
          for (const root of ['#gameChips', '#statChips']) {
            const row = document.querySelector(root);
            if (!row) continue;
            for (const el of row.querySelectorAll('button.chip')) {
              el.scrollIntoView({block:'nearest', inline:'center'});
              const r = el.getBoundingClientRect();
              const x = r.left + r.width/2, y = r.top + r.height/2;
              const top = document.elementFromPoint(x, y);
              const ok = top && (el === top || el.contains(top));
              out.push({ root, text: el.textContent.trim(), in_view: x>=0 && x<=innerWidth && y>=0 && y<=innerHeight, blocked: !ok, blocker: (!ok && top) ? (top.id||top.tagName) : null });
            }
            row.scrollLeft = 0;
          }
          return out;
        }"""
    )

    # ---- tabs ----
    results.append(act_and_record(page, f"{viewport}:tab My bets", lambda: page.locator("#tabBets").click(), bucket))
    shot("02-my-bets")
    # unlock with empty pass: clear stored pass temporarily
    page.evaluate("() => { try { localStorage.removeItem('fiq.slipPasscode'); } catch(e) {} const i=document.getElementById('betsPass'); if(i) i.value=''; }")
    # reload bets view
    page.locator("#tabPicker").click()
    page.wait_for_timeout(100)
    page.locator("#tabBets").click()
    page.wait_for_timeout(200)
    results.append(act_and_record(
        page, f"{viewport}:Show my bets (empty passcode)",
        lambda: page.locator("#betsUnlock").click(), bucket))
    # seed fake pass and click again — GET may 401 (effect) or be empty
    page.evaluate(f"() => {{ try {{ localStorage.setItem('fiq.slipPasscode', {json.dumps(FAKE_PASS)}); }} catch(e) {{}} const i=document.getElementById('betsPass'); if(i) i.value={json.dumps(FAKE_PASS)}; }}")
    results.append(act_and_record(
        page, f"{viewport}:Show my bets (stub passcode)",
        lambda: page.locator("#betsUnlock").click(), bucket, settle_ms=800))
    results.append(act_and_record(page, f"{viewport}:tab Picker", lambda: page.locator("#tabPicker").click(), bucket))

    # ---- filters: search, checkboxes ----
    ensure_picker(page)

    def set_search(q):
        page.locator("#fSearch").fill(q)

    # pick a player name from the board to search
    names = page.evaluate("() => [...document.querySelectorAll('.player-name b')].map(n => n.textContent.trim()).filter(Boolean)")
    sample_player = next((n for n in names if len(n) >= 3), "Mahomes")
    results.append(act_and_record(page, f"{viewport}:search player", lambda: set_search(sample_player), bucket))
    shot("03-search")
    results.append(act_and_record(page, f"{viewport}:search clear", lambda: set_search(""), bucket))

    results.append(act_and_record(page, f"{viewport}:Show finished games ON", lambda: page.locator("#fOpen").check(), bucket))
    shot("04-finished-on")
    results.append({"name": f"{viewport}:semantic audit (finished on)", "semantic": semantic_audit(page)})
    results.append(act_and_record(page, f"{viewport}:Show finished games OFF", lambda: page.locator("#fOpen").uncheck(), bucket))

    # sort / strong no: record player order
    results.append(act_and_record(page, f"{viewport}:Sort by best side ON", lambda: page.locator("#fBest").check(), bucket))
    shot("05-sort-best")
    results.append(act_and_record(page, f"{viewport}:Sort by best side OFF", lambda: page.locator("#fBest").uncheck(), bucket))

    results.append(act_and_record(page, f"{viewport}:Strong No/Under ON", lambda: page.locator("#fStrongNo").check(), bucket))
    shot("06-strong-no")
    results.append(act_and_record(page, f"{viewport}:Strong No/Under OFF", lambda: page.locator("#fStrongNo").uncheck(), bucket))

    # ---- game chips: All games, first 3 game chips, last game chip ----
    game_chips = page.evaluate("() => [...document.querySelectorAll('#gameChips button.chip')].map(b => b.textContent.trim())")
    if game_chips:
        # click a specific game, then All games
        specific = next((t for t in game_chips if t != "All games"), None)
        if specific:
            def click_game_chip(text=specific):
                page.locator("#gameChips").get_by_role("button", name=text, exact=True).click()
            results.append(act_and_record(page, f"{viewport}:game chip {specific}", lambda: click_game_chip(specific), bucket))
            results.append(act_and_record(page, f"{viewport}:game chip All games", lambda: click_game_chip("All games"), bucket))
        # last chip (often overflow on mobile)
        if len(game_chips) > 2:
            last = game_chips[-1]
            def click_last(text=last):
                loc = page.locator("#gameChips").get_by_role("button", name=text, exact=True)
                loc.scroll_into_view_if_needed()
                loc.click()
            results.append(act_and_record(page, f"{viewport}:game chip last ({last})", lambda: click_last(last), bucket))
            results.append(act_and_record(page, f"{viewport}:game chip All games (reset)", lambda: click_game_chip("All games"), bucket))

    # ---- stat chips ----
    stat_chips = page.evaluate("() => [...document.querySelectorAll('#statChips button.chip')].map(b => b.textContent.trim())")
    for label in ("Anytime TD", "Pass yds", "Total points", "Game winner", "Spread"):
        if label in stat_chips:
            def click_stat(text=label):
                page.locator("#statChips").get_by_role("button", name=text, exact=True).scroll_into_view_if_needed()
                page.locator("#statChips").get_by_role("button", name=text, exact=True).click()
            results.append(act_and_record(page, f"{viewport}:stat chip {label}", lambda: click_stat(label), bucket))
    if "All stats" in stat_chips:
        results.append(act_and_record(
            page, f"{viewport}:stat chip All stats",
            lambda: page.locator("#statChips").get_by_role("button", name="All stats", exact=True).click(), bucket))
    # cycle remaining stat chips quickly (skip already done)
    done = {"All stats", "Anytime TD", "Pass yds", "Total points", "Game winner", "Spread"}
    for label in stat_chips:
        if label in done:
            continue
        def click_stat2(text=label):
            loc = page.locator("#statChips").get_by_role("button", name=text, exact=True)
            loc.scroll_into_view_if_needed()
            loc.click()
        results.append(act_and_record(page, f"{viewport}:stat chip {label}", lambda: click_stat2(label), bucket))
    if "All stats" in stat_chips:
        page.locator("#statChips").get_by_role("button", name="All stats", exact=True).click()
        page.wait_for_timeout(150)

    # ---- pick buttons: player over/under, ATD yes/no, game winner/spread/total ----
    pick_cases = [
        (f"{viewport}:pick player Over", {"side": "over", "game_bet": False, "atd": False}),
        (f"{viewport}:pick player Under", {"side": "under", "game_bet": False, "atd": False}),
        (f"{viewport}:pick Anytime TD Yes", {"side": "over", "game_bet": False, "atd": True}),
        (f"{viewport}:pick Anytime TD No", {"side": "under", "game_bet": False, "atd": True}),
        (f"{viewport}:pick game winner", {"side": None, "game_bet": True, "atd": False}),
        (f"{viewport}:pick total/spread Over", {"side": "over", "game_bet": True, "atd": False}),
        (f"{viewport}:pick total/spread Under", {"side": "under", "game_bet": True, "atd": False}),
    ]
    # clear slip first
    page.evaluate("() => { const b=document.getElementById('clearSlip'); if(b) b.click(); }")
    page.wait_for_timeout(150)
    for name, kw in pick_cases:
        # isolate: clear, then one click
        page.evaluate("() => { const b=document.getElementById('clearSlip'); if(b) b.click(); }")
        page.wait_for_timeout(100)
        results.append(act_and_record(page, name, lambda kw=kw: click_first_enabled_pick(page, **kw), bucket))

    shot("07-after-picks")

    # --- r25 follow-up: toast text, toast overlap, slip labels ---
    page.evaluate("() => { const b=document.getElementById('clearSlip'); if(b) b.click(); }")
    page.wait_for_timeout(150)
    toast_spread = page.evaluate(r"""() => {
      const btn = [...document.querySelectorAll('button.pick')].find(b => /WAS \+4\.5/.test((b.innerText||'').replace(/\s+/g,' ')) && !b.disabled);
      if (!btn) return {ok:false, reason:'no WAS +4.5 button'};
      btn.scrollIntoView({block:'nearest', inline:'nearest'});
      btn.click();
      const t = document.getElementById('toast');
      return {ok:true, toast: t && !t.hidden ? (t.textContent||'').trim() : ''};
    }""")
    page.wait_for_timeout(200)
    toast_geom = page.evaluate("""() => {
      const t = document.getElementById('toast');
      if (!t || t.hidden) return {visible:false};
      const tr = t.getBoundingClientRect();
      const headerBottom = (document.querySelector('header.top') || {}).getBoundingClientRect?.().bottom || 0;
      const overlaps = (b) => {
        const r = b.getBoundingClientRect();
        if (r.width < 8 || r.height < 8) return false;
        const visible = {top: Math.max(r.top, headerBottom), bottom: r.bottom, left: r.left, right: r.right};
        if (visible.bottom - visible.top < 8) return false;
        return !(tr.right < visible.left || tr.left > visible.right || tr.bottom < visible.top || tr.top > visible.bottom);
      };
      const hits = [];
      const slip = document.getElementById('slip') || document.getElementById('slipToggle');
      if (slip && overlaps(slip)) hits.push('slip');
      for (const b of document.querySelectorAll('button.pick, #submit, #slipToggle, .tab')) {
        if (overlaps(b)) hits.push(b.id || (b.innerText||'').trim().slice(0,40));
      }
      return {visible:true, text:(t.textContent||'').trim(), top: Math.round(tr.top), hits};
    }""")
    # player Under, then read slip labels
    page.evaluate("() => { const b=document.getElementById('clearSlip'); if(b) b.click(); }")
    page.wait_for_timeout(100)
    click_first_enabled_pick(page, side="under", game_bet=False, atd=False)
    page.wait_for_timeout(200)
    if viewport == "mobile":
        ensure_slip_open(page, viewport)
    slip_labels = page.evaluate(r"""() => [...document.querySelectorAll('#legs .who')].map(n => (n.textContent||'').replace(/\s+/g,' ').trim())""")
    toast_player = page.evaluate("""() => { const t=document.getElementById('toast'); return t && !t.hidden ? (t.textContent||'').trim() : ''; }""")
    results.append({"name": f"{viewport}:toast WAS +4.5", "effect": True, "changed": {}, "console": [],
                    "toast_spread": toast_spread, "toast_geom": toast_geom})
    results.append({"name": f"{viewport}:slip labels", "effect": True, "changed": {}, "console": [],
                    "slip_labels": slip_labels, "toast_player": toast_player})
    # classify these into broken if they fail
    if not (toast_spread or {}).get("ok"):
        results[-2]["error"] = (toast_spread or {}).get("reason") or "no WAS +4.5"
    elif not re.search(r"^Added WAS \+4\.5\b", (toast_spread or {}).get("toast") or ""):
        results[-2]["error"] = "toast was " + repr((toast_spread or {}).get("toast"))
    elif re.search(r"CIN:", (toast_spread or {}).get("toast") or ""):
        results[-2]["error"] = "toast still prefixes CIN: " + repr(toast_spread.get("toast"))
    if (toast_geom or {}).get("hits"):
        results[-2]["error"] = (results[-2].get("error") or "") + " toast covers " + ",".join(toast_geom["hits"])
    bad_labels = [s for s in (slip_labels or []) if " · " in s or re.search(r"Under ·|Over ·|\([A-Z]{2,4}\)$", s) or re.match(r"^[A-Z]{2,4} \([A-Z]{2,4}\)", s)]
    # require player: side line phrase, or game form "X (spread|game winner|total points)"
    ok_label = [s for s in (slip_labels or []) if re.search(r": (Over|Under) \d+ ", s) or re.search(r"\((spread|game winner|total points)\)$", s) or ": No TD" in s or ": Yes, scores a TD" in s]
    if slip_labels and not ok_label:
        results[-1]["error"] = "unexpected slip labels: " + repr(slip_labels)
    if bad_labels:
        results[-1]["error"] = "old-style slip labels: " + repr(bad_labels)

    # --- missing model_p on a game line: show "-", do not add or send ---
    missing = page.evaluate("""() => {
      if (!globalThis.__FIQ || !__FIQ.injectMissingGameP) return {ok:false, reason:'no __FIQ hook'};
      const finite = __FIQ.legP({kind:'game', stat:'spread', model_p: 0.62}, 'under', 4.5);
      const missingP = __FIQ.legP({kind:'game', stat:'spread', model_p: null}, 'under', 4.5);
      const nanP = __FIQ.legP({kind:'game', stat:'spread', model_p: Number.NaN}, 'under', 4.5);
      const injected = __FIQ.injectMissingGameP();
      if (!injected) return {ok:false, reason:'inject failed', finite, missingP, nanP};
      const btn = [...document.querySelectorAll('button.pick')].find(b => (b.innerText||'').includes('+99.5'));
      const shown = btn ? ((btn.querySelector('.p')||{}).textContent || '').trim() : '';
      const viaClick = __FIQ.tryToggle(injected.line_id);
      __FIQ.removeInjected(injected.line_id);
      const still = __FIQ.slipHas(injected.line_id);
      return {
        ok: true, finite, missingP, nanP, shown, disabled: !!(btn && btn.disabled),
        added: viaClick.added, still, toast: viaClick.toast || '', label: injected.label,
      };
    }""")
    results.append({"name": f"{viewport}:missing model_p game line", "effect": True, "changed": {}, "console": [],
                    "missing_model_p": missing})
    if not (missing or {}).get("ok"):
        results[-1]["error"] = (missing or {}).get("reason") or "missing-model_p check failed"
    else:
        errs = []
        if missing.get("finite") is None or not (0.6 <= float(missing["finite"]) <= 0.63):
            errs.append("finite model_p not clamped: " + repr(missing.get("finite")))
        if missing.get("missingP") is not None:
            errs.append("null model_p should be null, got " + repr(missing.get("missingP")))
        if missing.get("nanP") is not None:
            errs.append("NaN model_p should be null, got " + repr(missing.get("nanP")))
        if not re.search(r"[-–]", missing.get("shown") or ""):
            errs.append("button did not show dash, got " + repr(missing.get("shown")))
        if not missing.get("disabled"):
            errs.append("button with no model_p was not disabled")
        if missing.get("added") or missing.get("still"):
            errs.append("leg with no model_p was added to the slip")
        if errs:
            results[-1]["error"] = "; ".join(errs)

    # ---- slip controls (need 2 legs + open sheet on mobile) ----
    ensure_picker(page)
    added = add_two_legs(page)
    results.append({"name": f"{viewport}:seed two legs", "added": added, "snap": snapshot(page)})
    ensure_slip_open(page, viewport)
    shot("08-slip-open")

    # slip toggle (mobile only; on desktop it's display:none)
    if viewport == "mobile":
        results.append(act_and_record(page, f"{viewport}:slip toggle close", lambda: page.locator("#slipToggle").click(), bucket))
        results.append(act_and_record(page, f"{viewport}:slip toggle open", lambda: page.locator("#slipToggle").click(), bucket))

    # mode radios
    results.append(act_and_record(
        page, f"{viewport}:mode Singles",
        lambda: page.locator(".seg.mode label", has_text="Singles").click(), bucket))
    results.append(act_and_record(
        page, f"{viewport}:mode Combo",
        lambda: page.locator(".seg.mode label", has_text="Combo").click(), bucket))

    # money radios (stay on paper after cycling live — confirm is auto-dismissed)
    results.append(act_and_record(
        page, f"{viewport}:money Live",
        lambda: page.locator(".seg.money label", has_text="Live").click(), bucket))
    results.append(act_and_record(
        page, f"{viewport}:money Paper",
        lambda: page.locator(".seg.money label", has_text="Paper").click(), bucket))

    # stake chips
    for amt in ("5", "10", "25"):
        results.append(act_and_record(
            page, f"{viewport}:stake ${amt}",
            lambda amt=amt: page.locator(f"[data-stake='{amt}']").click(), bucket))
    results.append(act_and_record(
        page, f"{viewport}:stake custom input",
        lambda: page.locator("#stake").fill("7"), bucket))

    results.append(act_and_record(
        page, f"{viewport}:note input",
        lambda: page.locator("#note").fill("ui-sweep"), bucket))

    # remove one leg (✕)
    def remove_one():
        btn = page.locator("#legs button.x").first
        if btn.count():
            btn.click()
    results.append(act_and_record(page, f"{viewport}:remove one leg", remove_one, bucket))
    # re-seed two legs for send + clear
    add_two_legs(page)
    ensure_slip_open(page, viewport)

    # Send (intercepted). Re-seed the fake passcode in case a prior 401 cleared it.
    page.evaluate(f"() => {{ try {{ localStorage.setItem('fiq.slipPasscode', {json.dumps(FAKE_PASS)}); }} catch (e) {{}} }}")
    results.append(act_and_record(
        page, f"{viewport}:Send to trade bot (stubbed)",
        lambda: page.locator("#submit").click(), bucket, settle_ms=800))
    shot("09-after-send")

    # if send cleared the slip, add legs again for clear-all
    snap = snapshot(page)
    if int(snap.get("legs") or 0) == 0:
        add_two_legs(page)
        ensure_slip_open(page, viewport)
    results.append(act_and_record(
        page, f"{viewport}:Clear all",
        lambda: page.locator("#clearSlip").click(), bucket))

    # history (may be hidden until a stubbed send landed)
    hist = page.locator("#historyBox")
    if hist.count() and not hist.is_hidden():
        results.append(act_and_record(
            page, f"{viewport}:Sent slips summary",
            lambda: page.locator("#historyBox > summary").click(), bucket))

    # Clear all when already empty (expected-noop)
    results.append(act_and_record(
        page, f"{viewport}:Clear all (already empty)",
        lambda: page.locator("#clearSlip").click(), bucket))

    shot("10-end")

    # ---- pick button audit: disabled vs enabled, blocked ----
    # Close the mobile sheet and jump to the top so we only flag picks that
    # should be tappable in the open viewport (not ones sitting under the slip).
    page.evaluate("() => { const s=document.getElementById('slip'); if (s) s.classList.remove('open'); window.scrollTo(0,0); }")
    page.wait_for_timeout(200)
    pick_audit = page.evaluate(
        """() => {
          const out = { total: 0, enabled: 0, disabled: 0, display_only: 0, blocked: 0, blocked_samples: [],
                        kinds: {} };
          const kindOf = b => {
            if (b.closest('.game-bets')) {
              const sec = b.closest('.gb-sec');
              const t = sec && sec.querySelector('.stat') ? sec.querySelector('.stat').textContent.trim() : 'game';
              return 'game:' + t;
            }
            const side = b.getAttribute('data-side') || '';
            if (b.closest('.atd-picks')) return side === 'under' ? 'atd:No' : 'atd:Yes';
            return side === 'under' ? 'player:Under' : 'player:Over';
          };
          const slip = document.getElementById('slip');
          const slipTop = (slip && getComputedStyle(slip).position === 'fixed') ? slip.getBoundingClientRect().top : innerHeight;
          for (const b of document.querySelectorAll('button.pick')) {
            out.total += 1;
            const k = kindOf(b);
            out.kinds[k] = (out.kinds[k] || 0) + 1;
            const displayOnly = !!b.closest('.display-only');
            if (displayOnly) out.display_only += 1;
            if (b.disabled) { out.disabled += 1; continue; }
            out.enabled += 1;
            const r = b.getBoundingClientRect();
            const x = r.left + r.width/2, y = r.top + r.height/2;
            if (r.width < 2 || x < 0 || y < 0 || x > innerWidth || y > slipTop) continue;
            const top = document.elementFromPoint(x, y);
            const ok = top && (b === top || b.contains(top));
            if (!ok) {
              out.blocked += 1;
              if (out.blocked_samples.length < 8) {
                out.blocked_samples.push({
                  text: (b.innerText||'').trim().replace(/\\s+/g,' ').slice(0,80),
                  title: (b.getAttribute('title')||'').slice(0,120),
                  blocker: top ? ((top.id ? '#'+top.id : '') + ':' + top.tagName.toLowerCase() + '.' + (top.className||'').toString().split(' ').slice(0,3).join('.')) : 'none',
                });
              }
            }
          }
          return out;
        }"""
    )

    # chip overflow affordance: is the chip row scrollable with no visible scrollbar?
    chip_overflow = page.evaluate(
        """() => {
          const rows = {};
          for (const id of ['gameChips','statChips']) {
            const el = document.getElementById(id);
            if (!el) continue;
            const st = getComputedStyle(el);
            rows[id] = {
              scrollWidth: el.scrollWidth, clientWidth: el.clientWidth,
              overflow: el.scrollWidth - el.clientWidth > 8,
              scrollbar: st.scrollbarWidth || '',
              chips: el.querySelectorAll('button.chip').length,
            };
          }
          return rows;
        }"""
    )

    return {
        "viewport": viewport,
        "inventory": inv,
        "chip_hits": chip_hits,
        "chip_overflow": chip_overflow,
        "overflow_chip_texts": overflow,
        "pick_audit": pick_audit,
        "results": results,
        "console": bucket["console"],
        "stubbed_posts": bucket["posts"],
        "boot_snap": results[0]["snap"] if results else {},
    }


def classify(report_vp):
    """Split actions into ok / dead / broken / expected-noop / blocked."""
    dead, broken, ok, noop, blocked = [], [], [], [], []
    expected_noop_suffixes = ("Clear all (already empty)",)
    for r in report_vp["results"]:
        if "effect" not in r:
            continue
        name = r["name"]
        errors = [c for c in r.get("console") or [] if c.get("type") in ("error", "pageerror")]
        if r.get("error") or errors:
            broken.append(r)
            continue
        # empty board after a filter that should have data
        after = r.get("after") or {}
        if after.get("view") == "picker" and after.get("game_count") == 0 and after.get("empty_text") and "search" not in name.lower() and "Strong No" not in name:
            # All-stats/all-games with empty board is broken if boot had games
            if "All " in name or name.endswith("OFF"):
                broken.append(r)
                continue
        if not r["effect"]:
            if name.endswith(expected_noop_suffixes) or "already empty" in name:
                noop.append(r)
            else:
                dead.append(r)
            continue
        ok.append(r)
    # inventory blocked: only keep controls still blocked after scroll-into-view (chip_hits)
    still_blocked = {(h.get("root"), h.get("text")) for h in (report_vp.get("chip_hits") or []) if h.get("blocked")}
    for item in report_vp["inventory"]:
        if item.get("blocked") and not item.get("hidden") and item.get("group") != "pick":
            if item.get("group") in ("game-chip", "stat-chip"):
                root = "#gameChips" if item["group"] == "game-chip" else "#statChips"
                if (root, item.get("text")) not in still_blocked:
                    continue
            blocked.append(item)
    for r in report_vp["results"]:
        for iss in r.get("semantic") or []:
            broken.append({"name": f"{report_vp['viewport']}:{iss.get('kind')}", "error": iss.get("text"), "semantic": iss, "effect": True, "console": []})
    # pick audit blocked
    pa = report_vp.get("pick_audit") or {}
    if pa.get("blocked"):
        blocked.append({"group": "pick", "text": f"{pa['blocked']} enabled pick(s) covered by another element",
                        "samples": pa.get("blocked_samples")})
    boot = report_vp.get("boot_snap") or {}
    if boot.get("game_count") == 0 and "Live slate not loaded" in (boot.get("week") or ""):
        broken.append({"name": f"{report_vp['viewport']}:boot", "error": "slate failed to load", "after": boot})
    return {"ok": ok, "dead": dead, "broken": broken, "expected_noop": noop, "blocked": blocked}


def summarize(all_vp):
    lines = []
    lines.append("# Football IQ UI sweep")
    lines.append("")
    for vp in all_vp:
        cls = classify(vp)
        boot = vp.get("boot_snap") or {}
        lines.append(f"## {vp['viewport']}")
        lines.append("")
        lines.append(f"- Week label: {boot.get('week')} · {boot.get('build')} · {boot.get('meta')}")
        lines.append(f"- Games shown: {boot.get('game_count')} · players {boot.get('player_count')} · pick buttons {boot.get('pick_count')}")
        inv = vp["inventory"]
        c = Counter(i["group"] for i in inv)
        vis = sum(1 for i in inv if not i["hidden"])
        lines.append(f"- Controls inventoried: {len(inv)} ({vis} visible) by group: " + ", ".join(f"{k}={v}" for k, v in sorted(c.items())))
        pa = vp.get("pick_audit") or {}
        lines.append(f"- Pick audit: total={pa.get('total')} enabled={pa.get('enabled')} disabled={pa.get('disabled')} display_only={pa.get('display_only')} blocked={pa.get('blocked')} kinds={pa.get('kinds')}")
        lines.append(f"- Chip overflow: {json.dumps(vp.get('chip_overflow'))}")
        lines.append(f"- Actions: ok={len(cls['ok'])} dead={len(cls['dead'])} broken={len(cls['broken'])} blocked={len(cls['blocked'])} expected_noop={len(cls['expected_noop'])}")
        if vp.get("console"):
            lines.append(f"- Console ({len(vp['console'])}): " + "; ".join(_clip(c['type']+':'+c['text'], 140) for c in vp["console"][:8]))
        lines.append("")
        for label, rows in (("DEAD (no effect)", cls["dead"]), ("BROKEN", cls["broken"]), ("BLOCKED", cls["blocked"])):
            lines.append(f"### {label}")
            if not rows:
                lines.append("None.")
            else:
                for r in rows:
                    if "name" in r and "effect" in r:
                        lines.append(f"- {r['name']}: changed={list((r.get('changed') or {}).keys())} error={r.get('error')} console={r.get('console')}")
                    else:
                        lines.append(f"- {r.get('group')} {r.get('id') or r.get('text')}: blocker={r.get('blocker') or r.get('samples')}")
            lines.append("")
        lines.append("### Actions")
        for r in vp["results"]:
            if "effect" not in r:
                continue
            flag = "OK" if r["effect"] else "NO-EFFECT"
            if r.get("error") or any(c.get("type") in ("error", "pageerror") for c in r.get("console") or []):
                flag = "BROKEN"
            ch = ",".join((r.get("changed") or {}).keys()) or "—"
            lines.append(f"- [{flag}] {r['name']}  changed: {ch}")
        lines.append("")
    return "\n".join(lines) + "\n"


def main():
    args = parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    vps = [v.strip() for v in args.viewports.split(",") if v.strip() in VIEWPORTS]
    if not vps:
        print("No valid viewports", file=sys.stderr)
        return 2

    all_vp = []
    with sync_playwright() as p:
        launch_kwargs = dict(headless=True, args=["--disable-dev-shm-usage"])
        # Prefer the full Chromium build when the headless shell isn't installed.
        for candidate in (
            Path.home() / ".cache/ms-playwright/chromium-1248/chrome-linux64/chrome",
            Path("/usr/bin/google-chrome"),
            Path("/usr/bin/chromium"),
        ):
            if candidate.exists():
                launch_kwargs["executable_path"] = str(candidate)
                break
        try:
            browser = p.chromium.launch(**launch_kwargs)
        except Exception:
            launch_kwargs.pop("executable_path", None)
            browser = p.chromium.launch(**launch_kwargs)
        try:
            for vp in vps:
                log = []
                context = browser.new_context(
                    viewport=VIEWPORTS[vp],
                    user_agent="FootballIQ-UI-Sweep/1.0",
                    locale="en-US",
                )
                page = context.new_page()
                page.set_default_timeout(args.timeout_ms)
                seed_storage(page)
                install_stubs(page, log)
                bucket_holder = {"console": [], "requests": [], "posts": []}
                attach_observers(page, bucket_holder)
                page.goto(args.url, wait_until="domcontentloaded")
                wait_ready(page, args.timeout_ms)
                # attach already recorded boot console
                report = sweep_viewport(page, vp, out)
                # merge early console
                report["console"] = bucket_holder["console"] + report.get("console", [])
                report["stubbed_posts"] = log + report.get("stubbed_posts", [])
                all_vp.append(report)
                context.close()
        finally:
            browser.close()

    report = {
        "url": args.url,
        "viewports": vps,
        "summaries": {vp["viewport"]: {
            **{k: len(v) if isinstance(v, list) else v for k, v in classify(vp).items() if k != "ok"},
            "ok": len(classify(vp)["ok"]),
            "boot": {k: (vp.get("boot_snap") or {}).get(k) for k in ("week", "meta", "game_count", "player_count", "pick_count", "banner", "empty_text")},
            "pick_audit": vp.get("pick_audit"),
            "chip_overflow": vp.get("chip_overflow"),
        } for vp in all_vp},
        "viewports_full": all_vp,
    }
    # drop bulky inventory text from the written JSON? keep it — useful.
    (out / "report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    md = summarize(all_vp)
    (out / "REPORT.md").write_text(md, encoding="utf-8")
    print(md)

    fail_on = {s.strip() for s in args.fail_on.split(",") if s.strip()}
    failed = []
    for vp in all_vp:
        cls = classify(vp)
        for sev in fail_on:
            if cls.get(sev):
                failed.append(f"{vp['viewport']}:{sev}={len(cls[sev])}")
    if failed:
        print("FAIL " + ", ".join(failed), file=sys.stderr)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
