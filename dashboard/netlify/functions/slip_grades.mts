// GET /api/slip-grades            latest slip report (bucket results, P&L, missed legs and why). Slip passcode required.
// GET /api/slip-grades?week=16    that week's stored report.   ?refresh=1  grade again now, then return it.
import type { Config, Context } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { gate, json } from "../lib/auth.mjs";
import { storeName } from "../lib/env_guard.mjs";
import { REPORT_STORE, runSlipGrades } from "../lib/slip_grades_io.mjs";

export default async (req: Request, context: Context) => {
  const denied = gate(context, req, { list: true });
  if (denied) return denied;
  const q = new URL(req.url).searchParams, wk = q.get("week");
  if (wk !== null && !/^[0-9]{1,2}$/.test(wk)) return json({ error: "week must be a number" }, 400);
  if (q.get("refresh") === "1") {
    const rep = await runSlipGrades(context, wk ? [Number(wk)] : undefined);
    return rep ? json(rep) : json({ error: "no slate yet" }, 503);
  }
  const store = getStore({ name: storeName(REPORT_STORE, context), consistency: "strong" });
  const rep = await store.get(wk ? `week-${wk}.json` : "latest.json", { type: "json" });
  return rep === null ? json({ error: "no slip report yet" }, 404) : json(rep);
};

export const config: Config = { path: "/api/slip-grades", method: "GET" };
