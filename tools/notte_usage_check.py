#!/usr/bin/env python3
"""Deterministic Notte usage check for the CFO (Nov 21 2026, t768s3191). No model calls.
For each function in ops/notte_usage_estimates.json: count runs in the trailing 7 days (Notte runs list API) -> est. USD,
compare with est_runs_per_week x alert_multiple. Also reports account month-to-date usage (GET /usage).
Breach -> prints 'CFO ALERT ...' lines and exits 2 (the workflow then opens/updates the GitHub issue 'CFO ALERT: Notte usage').
Env: NOTTE_API_KEY (never printed). --json OUT writes the report."""
import datetime as dt, json, os, sys, urllib.request
API = "https://api.notte.cc"; KEY = os.environ.get("NOTTE_API_KEY", "").strip()
CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ops", "notte_usage_estimates.json")))
def get(path):
    r = urllib.request.Request(API + path, headers={"Authorization": f"Bearer {KEY}", "User-Agent": "fiq-usage-check/1.0"})
    return json.load(urllib.request.urlopen(r, timeout=60))
def runs_since(fid, since):
    n, page = 0, 1
    while page <= 40:
        d = get(f"/functions/{fid}/runs?page={page}&page_size=100")
        for it in d.get("items", []):
            t = dt.datetime.fromisoformat(str(it["created_at"]).replace("Z", "+00:00"))
            if t >= since: n += 1
            else: return n
        if not d.get("has_next"): return n
        page += 1
    return n
def main():
    if not KEY: print("FAIL NOTTE_API_KEY not set"); return 1
    now = dt.datetime.now(dt.timezone.utc); since = now - dt.timedelta(days=7)
    usd, mult, rep, alerts = CFG["usd_per_run"], CFG["alert_multiple"], {"checked_utc": now.isoformat(timespec="seconds"), "functions": {}}, []
    for name, f in CFG["functions"].items():
        n = runs_since(f["function_id"], since); est = f["est_runs_per_week"]
        rep["functions"][name] = {"runs_7d": n, "est_runs_week": est, "usd_7d": round(n * usd, 4), "est_usd_week": round(est * usd, 4), "ratio": round(n / est, 2) if est else None}
        if est and n > mult * est: alerts.append(f"CFO ALERT {name}: {n} runs in 7 days (~${n*usd:.2f}) > {mult:g}x estimate {est} (~${est*usd:.2f})")
    u = get("/usage")
    rep["account"] = {k: u.get(k) for k in ("plan_type", "period", "function_count", "function_usage_cost", "total_cost", "subscription_limit_amount", "subscription_balance_amount", "is_usage_limit_exceeded")}
    if u.get("is_usage_limit_exceeded"): alerts.append("CFO ALERT account: Notte usage limit exceeded (no top-up/upgrade without CFO review)")
    rep["alerts"] = alerts
    for name, r in rep["functions"].items(): print(f"{name}: {r['runs_7d']} runs/7d (est {r['est_runs_week']}, x{r['ratio']}), ~${r['usd_7d']:.2f}")
    a = rep["account"]; print(f"account {a['period']}: function ${a['function_usage_cost']}, total ${a['total_cost']} of ${a['subscription_limit_amount']} subscription (balance ${a['subscription_balance_amount']})")
    for x in alerts: print(x)
    if "--json" in sys.argv: json.dump(rep, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
    print("NOTTE USAGE " + ("ALERT" if alerts else "OK"))
    return 2 if alerts else 0
if __name__ == "__main__": sys.exit(main())
