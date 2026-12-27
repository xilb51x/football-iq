// Scheduled slip grader (Dec 27 2026, James: "this should be automatically running"). Every 20 minutes: grade every
// dashboard slip of this week and last week by bucket, from the trade bot's settle results and the public results check.
// Plain code, no AI. Report: Netlify Blobs store "slip-grades" (private), read by /api/slip-grades.
import type { Config, Context } from "@netlify/functions";
import { runSlipGrades } from "../lib/slip_grades_io.mjs";

export default async (_req: Request, context: Context) => {
  const rep = await runSlipGrades(context);
  console.log(rep ? `slip-grades week ${rep.week}: ${rep.totals.won}/${rep.totals.slips} won, pnl ${rep.totals.pnl}` : "slip-grades: no slate");
};

export const config: Config = { schedule: "*/20 * * * *" };
