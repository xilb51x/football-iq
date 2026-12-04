#!/usr/bin/env python3
"""Render the Market activity panel locally with real Linemate data (no deploy, no network except the optional live slate).

  /workspace/.pwenv/bin/python dashboard/tests/market_flags_preview.py --out /workspace/fiq-market-flags-samples \
      [--lists tests/fixtures/linemate_lists_20261203.json] [--slate /tmp/live_slate.json]

Serves dashboard/web on 127.0.0.1 with /data/slate.json (the slate you pass, else a games-only slate from the fixture) and
/api/market-flags (built by the Notte function's own build_blob, then shaped by netlify/lib/market_flags.mjs, i.e. the same
code path as production). Takes PNG screenshots with headless Firefox. Display only: nothing is written anywhere but --out.
"""
import argparse, copy, importlib.util, json, pathlib, subprocess, sys, threading, time
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("mf", ROOT / "code/notte/football-market-flags/main.py")
mf = importlib.util.module_from_spec(spec); spec.loader.exec_module(mf)

def shape(blob, now_ms):
    js = "import {shapeForPage} from %s; const b=JSON.parse(process.argv[1]); console.log(JSON.stringify(shapeForPage(b, Number(process.argv[2]))))" % json.dumps((ROOT / "dashboard/netlify/lib/market_flags.mjs").as_uri())
    r = subprocess.run(["node", "--input-type=module", "-e", js, json.dumps(blob), str(now_ms)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

def build(lists_path, games, now, shift_kickoff=None, cad=(900, "game_day")):
    fx = json.load(open(lists_path))["lists"]
    recs = [mf.slim(e) for rows in fx.values() for e in rows]
    gs = copy.deepcopy(games)
    for g in gs:
        if shift_kickoff and g["game_id"] == shift_kickoff:
            g["kickoff"] = now + timedelta(hours=18); g["kickoff_et"] = g["kickoff"].replace(tzinfo=None).isoformat(timespec="seconds")
    return mf.build_blob(None, now, gs, recs, {t: {"entries": len(r)} for t, r in fx.items()}, cad[0], cad[1], None, 2026, 13)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True); ap.add_argument("--slate"); ap.add_argument("--lists", default=str(ROOT / "tests/fixtures/linemate_lists_20261203.json"))
    ap.add_argument("--games", default=str(ROOT / "tests/fixtures/slate_games_w13_20261203.json"))
    ap.add_argument("--now", help="ISO ET time the data was pulled (default: now)")
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    gj = json.load(open(a.games)); games = mf.slate_games(gj)
    now = datetime.fromisoformat(a.now).replace(tzinfo=mf.ET) if a.now else mf.now_et().replace(microsecond=0)
    live = build(a.lists, games, now)
    tnf_preview = build(a.lists, games, now, shift_kickoff="2026_13_KC_LA")
    stale = build(a.lists, games, now - timedelta(minutes=70))
    state = {"v": "live", "now_ms": int(now.timestamp() * 1000)}
    variants = {"live": live, "tnf_preview": tnf_preview, "stale": stale}
    slate = json.load(open(a.slate)) if a.slate else {"generated_at": now.isoformat(), "season": 2026, "week": 13, "source": "preview", "calibration": {}, "lines": [],
        "games": [{"game_id": g["game_id"], "away": g["away"], "home": g["home"], "kickoff_et": g["kickoff_et"], "frozen": bool(g.get("frozen")), "bets": []} for g in gj["games"]]}
    web = ROOT / "dashboard/web"
    class H(BaseHTTPRequestHandler):
        def log_message(self, *x): pass
        def send(self, code, body, ct):
            self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            p = self.path.split("?")[0]
            if p == "/data/slate.json": return self.send(200, json.dumps(slate).encode(), "application/json")
            if p == "/api/market-flags":
                return self.send(200, json.dumps(shape(variants[state["v"]], int(time.time() * 1000) if state["v"] != "stale" else state["now_ms"])).encode(), "application/json")
            if p.startswith("/api/") or p.startswith("/data/"): return self.send(404, b'{"error":"preview"}', "application/json")
            f = web / ("index.html" if p == "/" else p.lstrip("/"))
            if not f.is_file(): return self.send(404, b"nf", "text/plain")
            ct = {".js": "text/javascript", ".css": "text/css", ".html": "text/html", ".json": "application/json"}.get(f.suffix, "application/octet-stream")
            self.send(200, f.read_bytes(), ct)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    (out / "market_flags_live.json").write_text(json.dumps(shape(live, int(time.time() * 1000)), indent=1))
    from playwright.sync_api import sync_playwright
    shots = []
    with sync_playwright() as p:
        br = p.firefox.launch()
        def page(w, h, variant):
            state["v"] = variant
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 600 else 1)
            pg = ctx.new_page(); pg.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle"); pg.wait_for_selector("article.game"); pg.add_style_tag(content="article.game .player, article.game .atd-note, article.game .game-bets { display: none !important; } .top { position: static !important; } #slip { display: none !important; }"); pg.wait_for_timeout(1500)
            return ctx, pg
        def card(pg, gid, name, open_panel=True, how=False):
            c = pg.locator(f'article.game[data-game="{gid}"]')
            if open_panel and c.locator("details.mkt").count():
                if not c.locator("details.mkt").first.evaluate("e=>e.open"): c.locator("details.mkt > summary").first.click()
            if how and c.locator("details.mkt-how").count(): c.locator("details.mkt-how > summary").click()
            pg.wait_for_timeout(300)
            c.scroll_into_view_if_needed(); path = out / name; c.screenshot(path=str(path)); shots.append(str(path))
        ctx, pg = page(390, 844, "live")
        pg.screenshot(path=str(out / "00_board_top_collapsed_mobile.png")); shots.append(str(out / "00_board_top_collapsed_mobile.png"))
        card(pg, "2026_13_SF_NYG", "01_SF_at_NYG_panel_open_mobile.png")
        card(pg, "2026_13_SF_NYG", "02_SF_at_NYG_how_measured_mobile.png", how=True)
        card(pg, "2026_13_MIA_DEN", "03_MIA_at_DEN_panel_open_mobile.png")
        card(pg, "2026_13_LAC_TB", "04_LAC_at_TB_panel_open_mobile.png")
        card(pg, "2026_13_HOU_PIT", "05_HOU_at_PIT_panel_open_mobile.png")
        card(pg, "2026_13_DAL_SEA", "06_DAL_at_SEA_one_flag_mobile.png", open_panel=False)
        card(pg, "2026_13_KC_LA", "07_KC_at_LA_locked_at_kickoff_mobile.png")
        ctx.close()
        ctx, pg = page(390, 844, "tnf_preview")
        card(pg, "2026_13_KC_LA", "09_KC_at_LA_tnf_real_numbers_preview_mobile.png"); ctx.close()
        ctx, pg = page(390, 844, "stale")
        card(pg, "2026_13_SF_NYG", "10_stale_banner_mobile.png"); ctx.close()
        ctx, pg = page(1100, 900, "live")
        card(pg, "2026_13_SF_NYG", "11_SF_at_NYG_panel_open_desktop.png"); ctx.close()
        br.close()
    srv.shutdown()
    print("\n".join(shots))

if __name__ == "__main__": main()
