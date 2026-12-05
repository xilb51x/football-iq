// Previews must never reach the real trade bot. A Netlify deploy preview / branch deploy / local `netlify dev` shares the
// site's Blobs stores with production, so slip-related stores get a "-preview" suffix there and the Notte kick is skipped.
// Fail-safe direction: only the contexts listed here are "preview"; anything else (production, or an unexpected value)
// behaves exactly like production, so a real slip can never be silently swallowed.
export const PREVIEW_CONTEXTS = ["deploy-preview", "branch-deploy", "dev"];
export const isPreview = (context) => PREVIEW_CONTEXTS.includes(context?.deploy?.context);
export const storeName = (base, context) => (isPreview(context) ? `${base}-preview` : base);
