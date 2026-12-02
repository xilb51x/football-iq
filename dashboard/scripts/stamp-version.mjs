#!/usr/bin/env node
// Stamp dashboard/web/version.json with the short commit SHA for the header label.
// Netlify: COMMIT_REF / CACHED_COMMIT_REF. Local: git rev-parse HEAD, else {source:"dev"}.
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { writeFileSync } from "node:fs";

const here = dirname(fileURLToPath(import.meta.url));
const outPath = join(here, "..", "web", "version.json");

function cleanSha(v) {
  const s = String(v || "").trim().toLowerCase();
  if (!/^[0-9a-f]{7,40}$/.test(s)) return "";
  return s;
}

function gitHead() {
  try {
    return cleanSha(execFileSync("git", ["rev-parse", "HEAD"], {
      cwd: join(here, "..", ".."), encoding: "utf8", stdio: ["ignore", "pipe", "ignore"],
    }));
  } catch {
    return "";
  }
}

const envSha = cleanSha(process.env.COMMIT_REF) || cleanSha(process.env.CACHED_COMMIT_REF);
const sha = envSha || gitHead();
const out = {
  commit: sha ? sha.slice(0, 7) : "dev",
  commit_full: sha || null,
  source: envSha ? "netlify" : (sha ? "git" : "dev"),
};
writeFileSync(outPath, `${JSON.stringify(out)}\n`);
console.log(`stamped version.json ${out.commit} (${out.source})`);
