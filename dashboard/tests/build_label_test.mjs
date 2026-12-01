import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const code = fs.readFileSync(new URL("../web/app.js", import.meta.url), "utf8").replace(/boot\(\);/g, "");
const c = vm.createContext({ console, document: { getElementById: () => null, querySelector: () => ({ value: "combo" }) } });
vm.runInContext(code, c);

assert.equal(c.formatBuildLabel(null, null), "build dev");
assert.equal(c.formatBuildLabel({ source: "dev" }, { games: [] }), "build dev");
assert.equal(c.formatBuildLabel({ commit: "53f5728" }, null), "build 53f5728");
assert.equal(c.formatBuildLabel({ commit_full: "53f5728d82f23cfaa4668a251116b92fa0b07963", source: "netlify" }, {}), "build 53f5728");
assert.equal(
  c.formatBuildLabel({ commit: "53f5728" }, { games: [{ model_version: "live-1a22c1bc3b02_post_inactives" }] }),
  "build 53f5728 · model live-1a22c1bc3b02 post-inactives",
);
assert.equal(
  c.formatBuildLabel(
    { commit: "abc1234" },
    { games: [
      { model_version: "live-1a22c1bc3b02_post_inactives" },
      { model_version: "published-6d6a6c78d616" },
      { model_version: "live-1a22c1bc3b02_post_inactives" },
    ] },
  ),
  "build abc1234 · model live-1a22c1bc3b02 post-inactives · published-6d6a6c78d616",
);
assert.equal(
  c.formatBuildLabel(
    { commit: "abc1234" },
    { games: [
      { model_version: "a_post_inactives" },
      { model_version: "b" },
      { model_version: "c" },
    ] },
  ),
  "build abc1234 · model a post-inactives · b +1",
);
// Refuse to render junk as a SHA
assert.equal(c.formatBuildLabel({ commit: "<script>" }, null), "build dev");
console.log("build_label_test ok");
