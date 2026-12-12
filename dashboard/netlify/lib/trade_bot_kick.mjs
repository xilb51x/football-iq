// Fire-and-forget start of the live Notte football-trade-bot after a slip is stored.
// No more 3-minute cron (Dec 12 2026): the doorbell is the only intake trigger. Five after-game settle runs a week back it up
// (UTC: 45 4 ? * FRI, 30 0 ? * MON, 0 5 ? * MON, 0 5 ? * TUE, 0 14 ? * TUE). The bot's lease + per-slip claim prevent double-fills.
// Never log the API key or Authorization header.

export const TRADE_BOT_FUNCTION_ID = "0446f45f-df72-42db-a89a-d77a74e6d8b6";
export const NOTTE_RUN_START = `https://api.notte.cc/functions/${TRADE_BOT_FUNCTION_ID}/runs/start`;
export const ENV_KEY = "FOOTBALL_NOTTE_API_KEY";
const START_TIMEOUT_MS = 8000;
// Tests may set _test.fetchImpl so they do not replace global fetch (Blobs uses it too).
export const _test = { fetchImpl: null };

function envGet(name) {
  const fromNetlify = globalThis.Netlify?.env?.get?.(name);
  if (fromNetlify) return String(fromNetlify);
  const fromProc = typeof process !== "undefined" ? process.env?.[name] : "";
  return fromProc ? String(fromProc) : "";
}

function redact(s) {
  if (!s) return s;
  return String(s).replace(/Bearer\s+\S+/gi, "Bearer [redacted]").replace(envGet(ENV_KEY) ? new RegExp(envGet(ENV_KEY).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "g") : /$^/, "[redacted]");
}

/**
 * Start one run of the trade bot. Resolves after Notte accepts the run (202/200), not after the tick finishes.
 * Never throws: a failed kick leaves the slip queued until the next settle run (see header), so a kick failure close to kickoff can miss the game.
 * @returns {{ok:boolean, skipped?:string, status?:number, function_run_id?:string, error?:string}}
 */
export async function kickTradeBot({ fetch: fetchFn = (_test.fetchImpl || fetch), log = console } = {}) {
  const key = envGet(ENV_KEY).trim();
  if (!key) {
    log.warn?.("trade bot kick skipped: FOOTBALL_NOTTE_API_KEY unset");
    return { ok: false, skipped: "unset" };
  }
  try {
    const r = await fetchFn(NOTTE_RUN_START, {
      method: "POST",
      headers: {
        Authorization: "Bearer " + key,
        Accept: "application/json",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ stream: false }),
      redirect: "manual",
      signal: AbortSignal.timeout(START_TIMEOUT_MS),
    });
    let body = {};
    try { body = await r.json(); } catch { body = {}; }
    const runId = body.function_run_id || body.run_id || body.id || null;
    if (r.status === 202 || r.status === 200) {
      log.info?.("trade bot kick accepted", r.status, runId || "");
      return { ok: true, status: r.status, function_run_id: runId };
    }
    log.warn?.("trade bot kick failed", r.status);
    return { ok: false, status: r.status, error: `http ${r.status}` };
  } catch (e) {
    const msg = redact(String(e?.name || e?.message || e));
    log.warn?.("trade bot kick error", msg);
    return { ok: false, error: msg };
  }
}
