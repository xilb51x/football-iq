// Dec 27 2026: /api/slip-grades + the scheduled slip_grades_job against a local Netlify Blobs server. fetch of the public
// results CSVs is stubbed (no network).   cd dashboard && npm install && npx --yes tsx tests/slip_grades_fn_test.mts
import { getStore } from "@netlify/blobs";
import { BlobsServer } from "@netlify/blobs/server";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const env = new Map<string, string>();
(globalThis as any).Netlify = { env: { get: (k: string) => env.get(k), has: (k: string) => env.has(k), toObject: () => Object.fromEntries(env) } };
const token = "local-test", port = 19000 + Math.floor(Math.random() * 1000);
const server = new BlobsServer({ directory: mkdtempSync(join(tmpdir(), "blobs-")), port, token });
await server.start();
const blobsCtx = Buffer.from(JSON.stringify({ siteID: "test-site", token, edgeURL: `http://localhost:${port}`, uncachedEdgeURL: `http://localhost:${port}` })).toString("base64");
env.set("NETLIFY_BLOBS_CONTEXT", blobsCtx); process.env.NETLIFY_BLOBS_CONTEXT = blobsCtx;
const realFetch = globalThis.fetch;
const fetched: string[] = [];
globalThis.fetch = (async (url: any, o?: any) => {
  const u = String(url);
  if (!u.startsWith("https://raw.githubusercontent.com/")) return realFetch(url, o);
  fetched.push(u);
  if (u.endsWith("/week16/grades_lines.csv")) return new Response("game_id,team,player,stat,floor,prediction,ceiling,actual,tags,cause_summary\n2026_16_CIN_IND,IND,Tyler Warren,receptions,1,3,5,8,volume,\n");
  return new Response("not found", { status: 404 });
}) as any;

const errs: string[] = [];
const check = (ok: boolean, msg: string) => { console.log((ok ? "ok   " : "FAIL ") + msg); if (!ok) errs.push(msg); };
const ctx = { deploy: { context: "production" }, params: {} } as any;
const PASS = "test-passcode-0123456789"; env.set("SLIP_PASSCODE", PASS);
await getStore({ name: "football", consistency: "strong" }).setJSON("slate.json", { season: 2026, week: 16, lines: [] });
const legs = [{ line_id: "a", game_id: "2026_16_CIN_IND", team: "IND", player: "Tyler Warren", stat: "receptions", side: "under", threshold: 6, model_p: 0.7 },
              { line_id: "b", game_id: "2026_16_CIN_IND", team: "CIN", player: "Ja'Marr Chase", stat: "receptions", side: "under", threshold: 9, model_p: 0.69 }];
const ts = getStore({ name: "trade-slips", consistency: "strong" });
await ts.setJSON("s1", { slip_id: "s1", created_at: "2026-12-26T20:53:25Z", paper: false, status: "settled", stake_usd: 0.5,
  slip_json: { week: 16, season: 2026, legs }, result_json: { legs: [{ line_id: "a", won: false }, { line_id: "b", won: true }], pnl_usd: -0.5, paper_cost_usd: 0.5 } });
await ts.setJSON("s2", { slip_id: "s2", created_at: "2026-12-26T20:53:30Z", paper: false, status: "settled", stake_usd: 0.5,
  slip_json: { week: 16, season: 2026, note: "quick:high", legs: [legs[1]] }, result_json: { legs: [{ line_id: "b", won: true }], pnl_usd: 0.2, paper_cost_usd: 0.5 } });

const fn = (await import("../netlify/functions/slip_grades.mts")).default;
const job = (await import("../netlify/functions/slip_grades_job.mts")).default;
const get = (q = "", h: Record<string, string> = { "X-Slip-Passcode": PASS }) => fn(new Request(`http://x/api/slip-grades${q}`, { headers: h }), ctx);
check((await get("", {})).status === 401, "no passcode -> 401");
check((await get()).status === 404, "no report yet -> 404");
check((await get("?week=x")).status === 400, "bad week -> 400");
await job(new Request("http://x/"), ctx);
let r = await get(); const rep: any = await r.json();
check(r.status === 200 && rep.week === 16, "job stored latest.json for the slate week");
check(rep.buckets.Medium.slips === 1 && rep.buckets.Medium.lost === 1 && rep.buckets.High.won === 1, "buckets: Medium 0/1 (inferred), High 1/1 (note tag)");
check(rep.totals.pnl === -0.3, "P&L from the bot's settle: -0.30");
check(/Tyler Warren under 6 receptions \(70%\): got 8, above our whole range 1-5/.test(rep.lost_legs[0].why), "lost leg why from grades_lines.csv");
check(fetched.some(u => u.endsWith("/week16/grades_lines.csv")) && fetched.some(u => u.endsWith("/week15/grades_lines.csv")), "reads this week and last week's CSVs");
check((await get("?week=16")).status === 200, "week-16.json stored");
check((await get("?week=15")).status === 404, "empty past week not stored");
r = await get("?refresh=1&week=16");
check(r.status === 200 && (await r.json()).totals.slips === 2, "refresh=1 grades again now");
const preview = await fn(new Request("http://x/api/slip-grades", { headers: { "X-Slip-Passcode": PASS } }), { deploy: { context: "deploy-preview" }, params: {} } as any);
check(preview.status === 404, "deploy preview reads its own -preview store");
await server.stop();
if (errs.length) { console.error(`${errs.length} FAILED`); process.exit(1); }
console.log("slip_grades_fn_test: all ok");
