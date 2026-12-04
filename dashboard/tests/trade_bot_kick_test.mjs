// Unit tests for the fire-and-forget trade-bot kick. No network, no secrets.
//   cd dashboard && npx --yes tsx tests/trade_bot_kick_test.mjs      exit 0 = pass
import { kickTradeBot, NOTTE_RUN_START, ENV_KEY, TRADE_BOT_FUNCTION_ID } from "../netlify/lib/trade_bot_kick.mjs";

const errs = [];
const check = (ok, msg) => { console.log((ok ? "ok   " : "FAIL ") + msg); if (!ok) errs.push(msg); };

const logs = [];
const log = {
  info: (...a) => logs.push(["info", ...a.map(String)]),
  warn: (...a) => logs.push(["warn", ...a.map(String)]),
};
const SECRET = "test-notte-key-do-not-ship";

function logged() { return logs.map((x) => x.join(" ")).join("\n"); }

delete process.env[ENV_KEY];
logs.length = 0;
let r = await kickTradeBot({ fetch: async () => { throw new Error("should not fetch"); }, log });
check(r.ok === false && r.skipped === "unset", "unset key -> skip, no fetch");
check(!/should not fetch/.test(logged()), "unset key does not call fetch");

process.env[ENV_KEY] = SECRET;
logs.length = 0;
const calls = [];
r = await kickTradeBot({
  fetch: async (url, opts) => {
    calls.push({ url, opts });
    return { status: 202, json: async () => ({ function_run_id: "run-abc" }) };
  },
  log,
});
check(r.ok && r.status === 202 && r.function_run_id === "run-abc", "202 -> ok with run id");
check(calls.length === 1 && calls[0].url === NOTTE_RUN_START, "POST hits /functions/{id}/runs/start");
check(calls[0].opts.method === "POST", "method POST");
check(calls[0].opts.redirect === "manual", "redirect=manual so a 307 is not followed (fire-and-forget 202)");
check(JSON.parse(calls[0].opts.body).stream === false, "body stream:false");
check(calls[0].opts.headers.Authorization === "Bearer " + SECRET, "Authorization is Bearer token");
check(!("x-notte-api-key" in Object.fromEntries(Object.entries(calls[0].opts.headers).map(([k, v]) => [k.toLowerCase(), v]))),
  "no x-notte-api-key header (that would 307 to a blocking runner)");
check(calls[0].url.includes(TRADE_BOT_FUNCTION_ID), "path names the live trade-bot function");
check(!logged().includes(SECRET) && !logged().includes("Bearer " + SECRET), "logs do not contain the API key");

logs.length = 0;
r = await kickTradeBot({ fetch: async () => ({ status: 200, json: async () => ({ function_run_id: "run-200" }) }), log });
check(r.ok && r.status === 200, "200 is also accepted");

logs.length = 0;
r = await kickTradeBot({ fetch: async () => ({ status: 401, json: async () => ({ detail: "nope" }) }), log });
check(r.ok === false && r.status === 401, "401 -> failed kick, not thrown");
check(/trade bot kick failed 401/.test(logged()), "401 is logged without the body secret");
check(!logged().includes(SECRET), "401 log has no key");

logs.length = 0;
r = await kickTradeBot({ fetch: async () => { throw new Error("Bearer " + SECRET + " boom"); }, log });
check(r.ok === false && r.error && !r.error.includes(SECRET), "thrown error is redacted");
check(!logged().includes(SECRET), "error log has no key");

logs.length = 0;
r = await kickTradeBot({
  fetch: async () => { throw Object.assign(new Error("aborted"), { name: "TimeoutError" }); },
  log,
});
check(r.ok === false, "timeout -> failed kick, not thrown");

delete process.env[ENV_KEY];
console.log(errs.length ? `FAILED ${errs.length}` : "TRADE BOT KICK TESTS OK");
process.exit(errs.length ? 1 : 0);
