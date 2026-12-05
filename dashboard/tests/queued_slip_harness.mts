// Local stand-in for the Netlify site, for the browser test (tests/queued_slip_ui.py): serves dashboard/web, runs the REAL
// slate / slips / slip-draft functions against a local Blobs server, as a deploy preview (stores "-preview", bot never kicked).
//   npx tsx tests/queued_slip_harness.mts <port> <blobs-dir>     prints HARNESS READY <port> <NETLIFY_BLOBS_CONTEXT>
import { getStore } from "@netlify/blobs";
import { BlobsServer } from "@netlify/blobs/server";
import { createServer } from "node:http";
import { readFileSync, existsSync, mkdirSync } from "node:fs";
import { join, dirname, extname } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url)), WEB = join(HERE, "..", "web");
const port = +(process.argv[2] || 4180), dir = process.argv[3] || "/tmp/queued-slip-blobs";
mkdirSync(dir, { recursive: true });
const env = new Map<string, string>([["SLIP_PASSCODE", "harness-passcode-123456"]]);
(globalThis as any).Netlify = { env: { get: (k: string) => env.get(k), has: (k: string) => env.has(k), toObject: () => Object.fromEntries(env) } };
const bport = port + 1, token = "local-harness";
const bs = new BlobsServer({ directory: dir, port: bport, token }); await bs.start();
const ctxB64 = Buffer.from(JSON.stringify({ siteID: "harness", token, edgeURL: `http://localhost:${bport}`, uncachedEdgeURL: `http://localhost:${bport}` })).toString("base64");
process.env.NETLIFY_BLOBS_CONTEXT = ctxB64; env.set("NETLIFY_BLOBS_CONTEXT", ctxB64);
await getStore({ name: "football" }).set("slate.json", readFileSync(join(WEB, "sample", "slate.sample.json"), "utf8"));
const slateFn = (await import("../netlify/functions/slate.mts")).default;
const slipsFn = (await import("../netlify/functions/slips.mts")).default;
const draftFn = (await import("../netlify/functions/slip_draft.mts")).default;
const MIME: any = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json" };
const srv = createServer(async (req, res) => {
  const u = new URL(req.url || "/", `http://localhost:${port}`);
  const chunks: Buffer[] = []; for await (const c of req) chunks.push(c as Buffer);
  const body = chunks.length ? Buffer.concat(chunks) : undefined;
  const mk = () => new Request(u, { method: req.method, headers: req.headers as any, body: ["GET", "HEAD"].includes(req.method || "") ? undefined : body });
  const ctx = (params: any = {}) => ({ params, deploy: { context: "deploy-preview" } }) as any;
  let r: Response | null = null;
  if (u.pathname === "/data/slate.json") r = await slateFn(mk(), ctx());
  else if (u.pathname === "/api/slips") r = await slipsFn(mk(), ctx());
  else if (u.pathname.startsWith("/api/slips/")) r = await slipsFn(mk(), ctx({ id: u.pathname.split("/")[3] }));
  else if (u.pathname === "/api/slip-draft") r = await draftFn(mk(), ctx());
  else if (u.pathname.startsWith("/api/slip-draft/")) r = await draftFn(mk(), ctx({ action: u.pathname.split("/")[3] }));
  else if (u.pathname.startsWith("/api/") || u.pathname.startsWith("/data/")) r = new Response("{}", { status: 404 });
  if (r) { res.writeHead(r.status, Object.fromEntries(r.headers)); res.end(Buffer.from(await r.arrayBuffer())); return; }
  const f = join(WEB, u.pathname === "/" ? "index.html" : u.pathname);
  if (!f.startsWith(WEB) || !existsSync(f)) { res.writeHead(404); res.end("nf"); return; }
  res.writeHead(200, { "Content-Type": MIME[extname(f)] || "application/octet-stream", "Cache-Control": "no-store" }); res.end(readFileSync(f));
});
srv.listen(port, "127.0.0.1", () => console.log(`HARNESS READY ${port} ${ctxB64}`));
