// Gate for the slip endpoints. context.user is only set by Netlify Identity; Netlify's team-login / Private project
// protection stops anonymous visitors at the edge but does NOT pass a user to functions. So a request passes when it
// carries an Identity user, or when the site env var SITE_PROTECTION=private says the project is Private (set it only
// after turning Private on). Otherwise 401 (fail closed). ALLOWED_USER_IDS (comma list, optional) narrows Identity
// users. ALLOW_ANONYMOUS=1 is for `netlify dev` only. The slate (football numbers only) is not gated: see slate.mts.
export function gate(context) {
  const env = globalThis.Netlify?.env;
  if (env?.get("ALLOW_ANONYMOUS") === "1" && context?.deploy?.context === "dev") return null;
  const user = context?.user;
  if ((!user || !user.id) && env?.get("SITE_PROTECTION") === "private") return null;
  if (!user || !user.id) return deny("slips need the project set to Private (then set SITE_PROTECTION=private)");
  const allowed = (env?.get("ALLOWED_USER_IDS") || "").split(",").map(s => s.trim()).filter(Boolean);
  if (allowed.length && !allowed.includes(user.id)) return deny("this Netlify user is not allowed");
  return null;
}
export const HEADERS = { "Content-Type": "application/json", "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow" };
export const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: HEADERS });
export const deny = msg => json({ error: msg }, 401);
