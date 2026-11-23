// Gate for the slip endpoints. context.user is only set by Netlify Identity; Netlify's team login (sso_login, which
// is what makes this project Private) stops anonymous visitors at the edge but does NOT pass a user to functions, so
// "the site is Private" alone is not proof of who is posting.
//   Reads (GET slip status by id, public fields only): an Identity user, or SITE_PROTECTION=private.
//   List (GET /api/slips): the X-Slip-Passcode header must match SLIP_PASSCODE (12+ characters). Fail closed: Identity
//     or SITE_PROTECTION=private never open the list, because the site is public and a list shows every dashboard slip.
//   Writes (POST a slip): one of
//     a) the X-Slip-Passcode header matches the site env secret SLIP_PASSCODE (at least 12 characters). The page asks
//        for the passcode once and keeps it in the phone's local storage. Works behind the team login.
//     b) a Netlify Identity user whose id is in ALLOWED_USER_IDS (the list must be set; an empty list allows nobody).
//   Anything else is 401 (fail closed). SITE_PROTECTION=private never opens a write or the list by itself.
// ALLOW_ANONYMOUS=1 is honoured only under `netlify dev`. The slate (football numbers only) is not gated: see slate.mts.
import { createHash, timingSafeEqual } from "node:crypto";

export const PASSCODE_HEADER = "x-slip-passcode";
const MIN_PASSCODE = 12;
const sha = s => createHash("sha256").update(String(s), "utf8").digest();

export function passcodeOk(req, env) {
  const secret = env?.get("SLIP_PASSCODE") || "";
  if (secret.length < MIN_PASSCODE) return false;
  const given = req?.headers?.get?.(PASSCODE_HEADER) || "";
  if (!given || given.length > 256) return false;
  return timingSafeEqual(sha(given), sha(secret));
}

export function gate(context, req = null, { write = false, list = false } = {}) {
  const env = globalThis.Netlify?.env;
  if (env?.get("ALLOW_ANONYMOUS") === "1" && context?.deploy?.context === "dev") return null;
  const user = context?.user;
  const allowed = (env?.get("ALLOWED_USER_IDS") || "").split(",").map(s => s.trim()).filter(Boolean);
  const identityOk = !!(user && user.id) && allowed.includes(user.id);
  if (list) {
    if (passcodeOk(req, env)) return null;
    if (!(env?.get("SLIP_PASSCODE") || "")) return deny("slip list is off: the site secret SLIP_PASSCODE is not set", "passcode_unset");
    return deny("wrong or missing slip passcode", "passcode");
  }
  if (write) {
    if (identityOk || passcodeOk(req, env)) return null;
    if (!(env?.get("SLIP_PASSCODE") || "")) return deny("sending is off: the site secret SLIP_PASSCODE is not set", "passcode_unset");
    return deny("wrong or missing slip passcode", "passcode");
  }
  if (identityOk || (!(user && user.id) && env?.get("SITE_PROTECTION") === "private")) return null;
  if (user && user.id && !allowed.length) return null; // read-only public status for any Identity user
  return deny("slip status needs the project set to Private (then SITE_PROTECTION=private) or an allowed Netlify user");
}
export const HEADERS = { "Content-Type": "application/json", "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow" };
export const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: HEADERS });
export const deny = (msg, code = "auth") => json({ error: msg, code }, 401);
