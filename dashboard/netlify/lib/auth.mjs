// Gate for every dashboard endpoint. The Netlify project is set to Private, so Netlify asks for the owner's Netlify
// login before any request reaches the site and hands the signed-in user to functions as context.user. We fail
// closed: no user -> 401, even if the project is accidentally made public. ALLOWED_USER_IDS (comma list, optional)
// narrows it to specific Netlify user ids. ALLOW_ANONYMOUS=1 is for `netlify dev` only (context.user is undefined there).
export function gate(context) {
  const env = globalThis.Netlify?.env;
  if (env?.get("ALLOW_ANONYMOUS") === "1" && context?.deploy?.context === "dev") return null;
  const user = context?.user;
  if (!user || !user.id) return deny("sign in to Netlify to use this dashboard (the project must be Private)");
  const allowed = (env?.get("ALLOWED_USER_IDS") || "").split(",").map(s => s.trim()).filter(Boolean);
  if (allowed.length && !allowed.includes(user.id)) return deny("this Netlify user is not allowed");
  return null;
}
export const HEADERS = { "Content-Type": "application/json", "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow" };
export const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: HEADERS });
export const deny = msg => json({ error: msg }, 401);
