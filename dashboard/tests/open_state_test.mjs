// FIB-35: static checks that every collapsible on the board has a stable key and renderBoard saves/restores open state.
import fs from "node:fs";
const app = fs.readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
const html = fs.readFileSync(new URL("../web/index.html", import.meta.url), "utf8");
let bad = 0;
const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) bad++; };
ok(/const p = el\("details", \{ class: "player", "data-player":/.test(app), "player cards carry data-player");
ok(/class: "game-bets", "data-gb": g\.game_id/.test(app), "game-bets carry data-gb");
ok(/class: "gb-sec", "data-gbsec":/.test(app), "game-bets sections carry data-gbsec");
ok(/"data-line": l\.line_id/.test(app), "stat lines carry data-line");
ok(/"data-mkt": g\.game_id/.test(app), "market panels carry data-mkt");
const rb = app.slice(app.indexOf("function renderBoard() {"));
ok(rb.indexOf("osCapture();") > -1 && rb.indexOf("osCapture();") < rb.indexOf("board.replaceChildren()"), "renderBoard captures open state before rebuild");
ok(/osRestore\(\);/.test(rb), "renderBoard restores open state after rebuild");
ok(/document\.addEventListener\("toggle"/.test(app) && /\}, true\);/.test(app), "toggle listener in capture phase (toggle does not bubble)");
ok(/id="fKeepOpen"/.test(html), "Keep sections open toggle in the controls row");
ok(/fiq_keep_sections_open/.test(app), "Keep sections open persisted in localStorage");
console.log(bad ? `${bad} failed` : "OPEN STATE TESTS OK");
process.exit(bad ? 1 : 0);
