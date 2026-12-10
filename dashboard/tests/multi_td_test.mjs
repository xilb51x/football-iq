// 2+ / 3+ anytime TD: Poisson from the same td_prob (server curve in netlify/lib/slips.mjs).
import { pAtLeast, tdAtLeast } from "../netlify/lib/slips.mjs";
let fail = 0;
const t = (ok, msg) => { if (!ok) { fail++; console.error("FAIL", msg); } else console.log("ok", msg); };
const near = (a, b) => Math.abs(a - b) < 1e-9;
const m = { td_prob: 0.4 };
const lam = -Math.log(0.6);
t(near(pAtLeast(m, "anytime TD", 1), 0.4), "1+ TD equals td_prob");
t(near(pAtLeast(m, "anytime TD", 2), 1 - Math.exp(-lam) * (1 + lam)), "2+ TD is Poisson");
t(near(pAtLeast(m, "anytime TD", 3), 1 - Math.exp(-lam) * (1 + lam + lam * lam / 2)), "3+ TD is Poisson");
t(pAtLeast(m, "anytime TD", 1) > pAtLeast(m, "anytime TD", 2) && pAtLeast(m, "anytime TD", 2) > pAtLeast(m, "anytime TD", 3), "1+ > 2+ > 3+");
t(pAtLeast(m, "anytime TD", 4) === null, "4+ not offered");
t(pAtLeast({ td_prob: 0.05 }, "anytime TD", 3) === 0.01, "tiny chances clamp to 1%");
t(tdAtLeast(null, 2) === null, "no td_prob -> null");
if (fail) { console.error(`${fail} failed`); process.exit(1); }
