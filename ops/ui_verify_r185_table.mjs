// 轮 185 B4 结果表升级：导出必须跟着表走、筛选真的在筛、label 不许误勾 OA、390 档不溢出。
//
// 用法：node 输出/scripts/ui_verify_r185_table.mjs --base http://127.0.0.1:8168 --port 9448 \
//         --outdir code/yanban/docs/screenshots --prefix r185
// 退出码：0 = 判据全绿且出图；2 = 连不上/没挂载；3 = 有判据不成立（读数作废，不报喜）
//
// 为什么"期望行数"要从 /companion/paper/{pid} 的 JSON 算，而不是从 DOM 数：
// 从 DOM 数完再跟 DOM 比是循环论证（红了也不知道是筛错还是数错）。这里期望值 = 库里的原始数据 + 筛选规则，
// 实际值 = 屏幕上真的画出来几张卡，两边独立。
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8168";
const cdpPort = argv.port || "9448";
const outdir = argv.outdir || "code/yanban/docs/screenshots";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r185table-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1500", "about:blank"], { stdio: "ignore" });

let version = null;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); break; }
  catch { await sleep(500); }
}
if (!version) { console.log(`判读：连不上 CDP :${cdpPort} ⇒ RC=2`); edge.kill(); process.exit(2); }

const list = await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json();
const page = list.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0; const pending = new Map();
const send = (method, params = {}) => new Promise((res, rej) => {
  const mid = ++id; pending.set(mid, { res, rej });
  ws.send(JSON.stringify({ id: mid, method, params }));
});
ws.onmessage = e => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) {
    const { res, rej } = pending.get(m.id); pending.delete(m.id);
    m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result);
  }
};
await new Promise(r => ws.onopen = r);
const ev = async expr => {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 300));
  return r.result.value;
};

const fails = [];
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "✓" : "🔴"} ${name}${detail ? `｜${detail}` : ""}`);
  if (!ok) fails.push(name);
};

async function shoot(name, w, h, scrollSel) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  await ev(`(() => { const el = document.querySelector('${scrollSel}');
    if (el) el.scrollIntoView({ block: "center" }); return 1; })()`);
  await sleep(500);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${argv.prefix || "r185"}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
}

// React 受控输入：必须走原生 setter / 对 select 要走 HTMLSelectElement 的 value setter
const setSel = (sel, value) => ev(`(() => {
  const el = document.querySelector('${sel}'); if (!el) return "none";
  Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set.call(el, ${JSON.stringify(String(value))});
  el.dispatchEvent(new Event("change", { bubbles: true })); return el.value; })()`);
const clickEl = sel => ev(`(() => { const el = document.querySelector('${sel}');
  if (!el) return "none"; el.click(); return String(!!el.checked); })()`);

const COMPOSER = `input[placeholder^="说说你想研究"]`;
const BAR = `[data-testid="filter-bar"]`;

// 一把读回：三颗导出键的 href、四颗控件的当前值、屏上卡片数、横向溢出、label 结构
//
// 🔴 卡片数只能数 `[id^="paper-"]`（Companion.tsx:1092 每张卡 `id={`paper-${i+1}`}`），
//    不能数 `a[href^="#paper-"]`：后者是正文里的角标链接（linkifyCitations 把 [1] 变成 #paper-1），
//    首跑就是被它骗了——桩回复里有 [1][2] 两个角标，于是 rows 恒等于 2、筛怎么设都不动，
//    "筛选真的在筛"这条判据会被读成"屏上一直 2 篇"。两个数都印出来，下次选错一眼就看得出。
const readBar = () => ev(`(() => {
  const hrefs = {}; document.querySelectorAll('a[download]').forEach(a => {
    const m = /format=(\\w+)/.exec(a.href || ""); if (m) hrefs[m[1]] = a.getAttribute("href"); });
  const sel = i => { const e = document.querySelectorAll('select')[i]; return e ? e.value : null; };
  const oaBox = Array.from(document.querySelectorAll('input[type=checkbox]'))
    .find(c => (c.closest("label") || {}).textContent?.includes("只要 OA"));
  const labelsWithSelect = Array.from(document.querySelectorAll("label"))
    .filter(l => l.textContent.includes("只要 OA") && l.querySelector("select")).length;
  return { hrefs, year: sel(0), citMin: sel(1), sortBy: sel(2),
    oa: oaBox ? oaBox.checked : null,
    rows: document.querySelectorAll('[id^="paper-"]').length,
    citeLinks: document.querySelectorAll('a[href^="#paper-"]').length,
    overflowX: document.documentElement.scrollWidth - window.innerWidth,
    barVisible: !!document.querySelector('${BAR}') && (document.querySelector('${BAR}')||{}).offsetParent !== null,
    labelsWithSelect }; })()`);

const libOf = pid => ev(`fetch("/companion/paper/${pid}").then(r => r.json()).then(j =>
  (j.papers || []).map(p => ({ year: p.year || 0, cites: p.citation_count || 0, oa: !!p.open_access })))`);
// project_id 从产品自己拼出来的导出 URL 里读（面板的论文是 done 事件带进来的，页面没发过 /paper/{pid} 的 GET，
// performance 里根本没有这条资源——首跑 pid 读成空就是这个原因）。
const getPid = () => ev(`(() => {
  const a = document.querySelector('a[download]'); if (!a) return "";
  const m = /\\/companion\\/paper\\/([^/]+)\\/export/.exec(a.getAttribute("href") || "");
  return m ? decodeURIComponent(m[1]) : ""; })()`);
// 窄屏右栏默认收起（Companion.tsx:909 panelOpen=false ⇒ hidden），先点"论文·知识库"把它拉开再量
const openDrawer = () => ev(`(() => {
  const b = Array.from(document.querySelectorAll("button"))
    .find(x => /论文·知识库|收起面板/.test(x.textContent || ""));
  if (!b) return "none"; b.click(); return b.textContent.trim(); })()`);

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }

// 先跑一轮把论文带进库（夹具桩：三篇，年份/被引/OA 故意错开 + 0.42s）
await ev(`(() => { const i = document.querySelector('${COMPOSER}');
  const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
  d.set.call(i, "我们实验室在做光伏功率预测，我想找一个还没人做的点");
  i.dispatchEvent(new Event("input", { bubbles: true })); return 1; })()`);
await ev(`(() => { const i = document.querySelector('${COMPOSER}');
  i.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); return 1; })()`);
let bar = null;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  bar = await readBar();
  if (bar.rows > 0) break;
}
check("跑完一轮后表里有卡片（右面板真的渲染了结果表）", bar.rows > 0, `rows=${bar.rows} 正文角标=${bar.citeLinks}`);

const pid = await getPid();
check("从产品自己拼的导出 URL 里读到 project_id", !!pid, `pid=${pid}`);
const lib = await libOf(pid);
console.log(`  库里的料（后端给的原值）：${JSON.stringify(lib)}`);
// 不设筛选时"屏上卡片数 == 库里篇数"——这条是上面那个选择器的自检：
// 数错元素（首跑数成正文角标）在这里就会红。
check("不设筛选：屏上卡片数 == 后端库里的篇数", bar.rows === lib.length,
  `rows=${bar.rows} lib=${lib.length}`);

check("筛选条本身带 data-testid（判据选得中，不靠 DOM 顺序猜）", bar.barVisible, `barVisible=${bar.barVisible}`);
check("三颗导出键都在（CSV / RIS / BibTeX）", ["csv", "ris", "bib"].every(k => !!bar.hrefs[k]),
  Object.keys(bar.hrefs).join(","));
check("每颗导出键都带上四颗筛选状态",
  ["csv", "ris", "bib"].every(k => /year_from=/.test(bar.hrefs[k] || "")
    && /open_access=/.test(bar.hrefs[k] || "") && /min_citations=/.test(bar.hrefs[k] || "")
    && /sort=/.test(bar.hrefs[k] || "")), (bar.hrefs.csv || "").split("?")[1]);
check("OA 那颗 label 里没有 select（点下拉不会误勾选）", bar.labelsWithSelect === 0, `含 select 的 label 数=${bar.labelsWithSelect}`);

// 收紧年份 → 屏上行数必须等于"库里年份达标的篇数"，且导出 href 跟着变
const YEAR = 2025;
await setSel("select", YEAR);
await sleep(700);
bar = await readBar();
const want = lib.filter(p => p.year >= YEAR).length;
check(`设成 ${YEAR} 年起：屏上行数 == 库里达标的篇数`, bar.rows === want, `rows=${bar.rows} want=${want} lib=${JSON.stringify(lib.map(p => p.year))}`);
check("设成 2025 年后，三颗导出键的 year_from 都变了",
  ["csv", "ris", "bib"].every(k => (bar.hrefs[k] || "").includes(`year_from=${YEAR}`)),
  (bar.hrefs.csv || "").split("?")[1]);

// 勾上只要 OA → 行数与导出参数都要跟着动
await clickEl('input[type=checkbox]');
await sleep(700);
bar = await readBar();
const wantOa = lib.filter(p => p.year >= YEAR && p.oa).length;
check("勾「只要 OA」：行数 == 库里同时满足两条的篇数", bar.rows === wantOa, `rows=${bar.rows} want=${wantOa}`);
check("勾了 OA 之后导出键带 open_access=1", (bar.hrefs.csv || "").includes("open_access=1"),
  (bar.hrefs.csv || "").split("?")[1]);
check("反向对照：勾上 OA 后 open_access=0 这个串不该还在",
  !(bar.hrefs.csv || "").includes("open_access=0"), bar.hrefs.csv);

// 换排序 → sort 参数要跟着变（表与导出用同一个 sort）
const sortByVal = await ev(`(() => { const s = document.querySelectorAll('select')[2];
  Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set.call(s, "citations");
  s.dispatchEvent(new Event("change", { bubbles: true })); return s.value; })()`);
await sleep(700);
bar = await readBar();
check("排序换到「按被引」后导出键带 sort=citations", sortByVal === "citations" && (bar.hrefs.csv || "").includes("sort=citations"),
  `sortByVal=${sortByVal} href=${(bar.hrefs.csv || "").split("?")[1]}`);

// 真下载一次 CSV，核对行数与表内一致（这才叫"导出内容与表内逐行一致"，不是只看 href）
// 🔴 BOM 只能用字节读：fetch().text() 会按 UTF-8 解码并**吃掉** BOM（首跑 bom=false 就是这么来的，
//    是仪器不会量，不是产品没写）。行数从解码后的正文数，BOM 从原始字节判。
const dl = await ev(`fetch(${JSON.stringify(bar.hrefs.csv)}).then(r => r.arrayBuffer()).then(async b => {
  const bytes = new Uint8Array(b);
  const t = await new Response(b).text();
  const lines = t.replace(/^\\uFEFF/, "").trim().split("\\n");
  return { head: lines[0], n: lines.length - 1,
    bom: bytes[0] === 0xEF && bytes[1] === 0xBB && bytes[2] === 0xBF,
    crlf: t.includes("\\r\\n") }; })`);
check("真的下载 CSV：数据行数 == 屏上行数", dl.n === bar.rows, `csv行=${dl.n} 屏上=${bar.rows} 表头=${dl.head}`);
check("CSV 带 BOM（Excel 打开中文标题不乱码）", dl.bom === true, `首三字节=${dl.bom ? "EF BB BF" : "不是"}`);
check("CSV 内部不掺 CRLF", dl.crlf === false, `crlf=${dl.crlf}`);

await shoot("table_1280", 1280, 1500, BAR);
// 窄屏右栏是收起的（panelOpen=false ⇒ hidden），先点"论文·知识库"把抽屉拉开，再看筛选条与溢出
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await sleep(700);
const toggle = await openDrawer();
await sleep(700);
await shoot("table_390", 390, 844, BAR);
const narrow = await readBar();
check("390 档：拉开抽屉后筛选条可见且横向溢出 0", toggle !== "none" && narrow.barVisible && narrow.overflowX === 0,
  `开关="${toggle}" visible=${narrow.barVisible} overflowX=${narrow.overflowX}`);
check("390 档：输入框还在（窄屏没被筛选条挤掉）",
  await ev(`!!document.querySelector('${COMPOSER}')`));

console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
edge.kill();
ws.close();
process.exit(fails.length ? 3 : 0);
