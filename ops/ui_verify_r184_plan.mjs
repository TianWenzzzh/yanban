// 轮 184 B3 检索意图卡：卡上那串检索式必须读得出「来自后端」，改完必须看得出「已经改到库里」，
// 而且打开卡/存范围这两步一次检索都不许发（CDP 无头 Edge 目视 + 读数）。
//
// 用法：node 输出/scripts/ui_verify_r184_plan.mjs --base http://127.0.0.1:8167 --port 9447 \
//         --outdir code/yanban/docs/screenshots --prefix r184
// 退出码：0 = 判据全绿且出图；2 = 连不上/没挂载；3 = 有判据不成立（读数作废，不报喜）
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8167";
const cdpPort = argv.port || "9447";
const outdir = argv.outdir || "code/yanban/docs/screenshots";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r184plan-"));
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

async function shoot(name, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  await ev(`(() => { const el = document.querySelector('[data-testid="search-plan"]');
    if (el) el.scrollIntoView({ block: "center" }); return 1; })()`);
  await sleep(500);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${argv.prefix || "r184"}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
}

// React 受控输入：必须走原生 setter，直接改 .value 不会触发 onChange
const setVal = (sel, value) => ev(`(() => {
  const el = document.querySelector('${sel}'); if (!el) return "none";
  const proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(el, ${JSON.stringify(value)});
  el.dispatchEvent(new Event("input", { bubbles: true })); return el.value; })()`);

const CARD = `(() => {
  const el = document.querySelector('[data-testid="search-plan"]');
  if (!el) return null;
  const q = el.querySelector("code");
  return { present: true, query: (q ? q.textContent : "").trim(),
    topic: (document.querySelector('[data-testid="plan-topic"]') || {}).value ?? null,
    year: (document.querySelector('[data-testid="plan-year"]') || {}).value ?? null,
    oa: (document.querySelector('[data-testid="plan-oa"]') || {}).checked ?? null,
    note: ((document.querySelector('[data-testid="plan-note"]') || {}).textContent || "").trim(),
    runDisabled: !!(document.querySelector('[data-testid="plan-run"]') || {}).disabled,
    visible: el.offsetParent !== null,
    w: Math.round(el.getBoundingClientRect().width),
    overflowX: document.documentElement.scrollWidth - window.innerWidth }; })()`;

// 从页面自己的请求日志里把 project_id 抠出来（前端只把它放在 URL 里，没有别的地方能读到）
const getPid = () => ev(`(() => {
  const n = performance.getEntriesByType("resource").map(x => x.name)
    .filter(x => /\\/companion\\/intent\\/plan\\//.test(x)).pop();
  return n ? decodeURIComponent(n.split("/").pop()) : ""; })()`);
const getPlan = pid => ev(`fetch("/companion/intent/plan/${pid}").then(r => r.json())`);

const basis = () => ev(`(() => {
  const el = document.querySelector('[data-testid="evidence-basis"]');
  return el ? el.innerText.replace(/\\s+/g, " ") : ""; })()`);

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }

// 第一轮：说出主题 → 后端捕获 topic → 卡应当出现
const COMPOSER = `input[placeholder^="说说你想研究"]`;
// 🔴 必须按 placeholder 选输入框：卡出现后页面上第一个 input 就是「研究主题」那颗，
//    再写 querySelector("input") 会把主题改成"就按这个范围查一下"，测的就不是发送那一腿了。
await setVal(COMPOSER, "我们实验室在做光伏功率预测，我想找一个还没人做的点");
await sleep(200);
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return 1; })()`);
for (let i = 0; i < 40; i++) { if (await ev(`!!document.querySelector('[data-testid="search-plan"]')`)) break; await sleep(1000); }

const pid = await getPid();
check("第一轮之后拿到了 project_id（卡确实按项目取过后端）", !!pid, pid);
let card = await ev(CARD);
console.log("  卡读数（初始）：", JSON.stringify(card));
check("卡出现了（有主题才摆卡，没主题不摆空卡）", !!card && card.present && card.query.length > 0);

const plan0 = await getPlan(pid);
console.log("  后端预览：", JSON.stringify(plan0));
check("卡上那串检索式与后端 GET /intent/plan 给的一字不差", card.query === plan0.query,
  JSON.stringify({ card: card.query, backend: plan0.query }));
const b0 = await basis();
console.log("  计数条：", b0);
// 🔴 判据里的空格/单位形状必须按**渲染出来的那行**写：这格是「检索耗时 ms 420」，
//    按 /检索耗时\s*\d/ 去匹配会永远匹配不上——红了的是尺子，不是产品。
check("计数条出现「检索耗时」且是个非零数（夹具里睡了 0.42s，所以读数应 ≥420）",
  Number((b0.match(/检索耗时\s*ms\s*(\d+)/) || [])[1]) >= 420, b0.slice(0, 160));

// 展开 → 槽位里的初值必须等于后端给的值（不是前端自己造的默认）
await ev(`document.querySelector('[data-testid="search-plan-toggle"]').click()`);
await sleep(400);
card = await ev(CARD);
check("展开后主题槽初值 = 后端 topic", card.topic === plan0.topic, JSON.stringify({ ui: card.topic, be: plan0.topic }));
check("展开后年份槽初值 = 后端 year_from（null 就读空）",
  card.year === (plan0.year_from == null ? "" : String(plan0.year_from)), JSON.stringify({ ui: card.year, be: plan0.year_from }));
check("展开后 OA 勾 = 后端 open_access", card.oa === plan0.open_access, JSON.stringify({ ui: card.oa, be: plan0.open_access }));
check("输入框还空着时「按这个范围检索」是禁用的（不许一发出去就偷偷查）", card.runDisabled === true);

// 改两颗槽位 → 记下范围
const NEW_TOPIC = "day-ahead photovoltaic power forecasting";
await setVal('[data-testid="plan-topic"]', NEW_TOPIC);
await setVal('[data-testid="plan-year"]', "2022");
await ev(`document.querySelector('[data-testid="plan-oa"]').click()`);
await sleep(200);
await ev(`document.querySelector('[data-testid="plan-save"]').click()`);
for (let i = 0; i < 12; i++) {
  card = await ev(CARD);
  if (/已记下/.test(card.note)) break;
  await sleep(500);
}
const plan1 = await getPlan(pid);
console.log("  存完的卡：", JSON.stringify(card));
console.log("  存完的后端：", JSON.stringify(plan1));
check("改完检索式真的变了（卡上那串 ≠ 改前那串）", card.query === NEW_TOPIC && plan1.query === NEW_TOPIC,
  JSON.stringify({ card: card.query, be: plan1.query, before: plan0.query }));
check("年份落到后端（GET 回来 2022，不是只显示改了）", plan1.year_from === 2022, String(plan1.year_from));
check("OA 落到后端", plan1.open_access === true, String(plan1.open_access));
check("回执把「这一步没有去查」说出来", /还没查|没有去查|下一轮/.test(card.note), card.note.slice(0, 120));
// changed 只在 POST 的响应里（GET 是预览，不带账），所以这里读的是卡上回执列出的字段数
const listed = (card.note.match(/已记下：([^（]+)（/) || [, ""])[1].split("、").filter(Boolean);
check("改了 3 项就在回执里记 3 项的账", listed.length === 3 && listed[0] === "topic", JSON.stringify(listed));
await shoot("plan_saved", 1280, 1500);

// 非法年份：必须当场拒绝，不许静默忽略
await setVal('[data-testid="plan-year"]', "近几年");
await ev(`document.querySelector('[data-testid="plan-save"]').click()`);
await sleep(900);
const bad = await ev(CARD);
const planAfterBad = await getPlan(pid);
check("非四位数字的年份被挡下并给话说（不是点了没反应）", /四位数字/.test(bad.note), bad.note.slice(0, 90));
check("非法那次没把已存的范围改掉", planAfterBad.year_from === 2022, String(planAfterBad.year_from));

// 启动：带着新范围发一轮。计数条那四个数在桩里本来就一样，所以"这一轮真发出去了"
// 只能看气泡数——正文角标是每条回复各一套，多一条回复就多一组 #paper-* 锚点。
// 上一格里留下的非法年份还在框里：先证明"这时启动按钮是灰的"（点了没反应=假按钮），再改回合法值。
await setVal(COMPOSER, "就按这个范围查一下");
await sleep(400);
const blocked = await ev(CARD);
check("年份非法时「按这个范围检索」是灰的（不给点了没反应的按钮）", blocked.runDisabled === true,
  JSON.stringify({ year: blocked.year, runDisabled: blocked.runDisabled }));
await setVal('[data-testid="plan-year"]', "2023");
await sleep(400);
const unblocked = await ev(CARD);
check("改回合法年份后这颗按钮自己变可点（不用刷新页面）", unblocked.runDisabled === false,
  JSON.stringify({ year: unblocked.year, runDisabled: unblocked.runDisabled }));
const anchors0 = await ev(`document.querySelectorAll('a[href^="#paper-"]').length`);
await ev(`document.querySelector('[data-testid="plan-run"]').click()`);
let anchors1 = anchors0;
for (let i = 0; i < 30; i++) {
  await sleep(1000);
  anchors1 = await ev(`document.querySelectorAll('a[href^="#paper-"]').length`);
  if (anchors1 > anchors0) break;
}
check("点「按这个范围检索」真的发出去了一轮（气泡多了一条）",
  anchors1 > anchors0, JSON.stringify({ before: anchors0, after: anchors1 }));
const card2 = await ev(CARD);
const plan2 = await getPlan(pid);
console.log("  启动后的卡：", JSON.stringify(card2), "后端：", JSON.stringify(plan2));
check("点启动之后卡还在、检索式仍是改后那串（没被这一轮的话覆盖掉）",
  card2.query === NEW_TOPIC && plan2.query === NEW_TOPIC, JSON.stringify({ card: card2.query, be: plan2.query }));
const b2 = await basis();
console.log("  启动后的计数条：", b2);
check("启动这一轮真读了数（引擎返回那格有数字）", /引擎返回\s*\d/.test(b2), b2.slice(0, 160));

// 窄屏：卡不许撑破视口，也不能把输入框挤掉
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 900, deviceScaleFactor: 1, mobile: false });
await sleep(700);
const narrow = await ev(CARD);
const composerVisible = await ev(`(() => {
  const i = document.querySelector('input[placeholder^="说说你想研究"]');
  if (!i) return { ok: false }; const r = i.getBoundingClientRect();
  return { ok: i.offsetParent !== null && r.width > 100, w: Math.round(r.width), bottom: Math.round(r.bottom) }; })()`);
check("390：卡可见、宽度不超视口、页面零横向溢出",
  narrow.visible && narrow.w > 0 && narrow.w <= 390 && narrow.overflowX <= 0,
  JSON.stringify(narrow));
check("390：输入框还在（卡不能把 composer 挤没）", composerVisible.ok, JSON.stringify(composerVisible));
await shoot("plan_390", 390, 900);
await shoot("plan_1280", 1280, 1500);

edge.kill();
if (fails.length) {
  console.log(`判读：${fails.length} 条判据不成立 ⇒ 读数作废（RC=3）：${fails.join("；")}`);
  process.exit(3);
}
console.log("判读：全部判据成立，图已落 docs/screenshots（RC=0）");
