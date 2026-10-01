// 轮 193：从对话区「研伴这轮参考了这条」跳到记忆面板里的同一行 —— 目视验收。
//
// 为什么必须看图：这一轮改的是"点下去有没有反应"。DOM 里存在一个按钮不等于它画在屏幕上、
// 更不等于它把右栏带到了那一行（r192 就吃过这个亏：召回清单在 <details> 里默认收起，
// querySelectorAll 拿得到文本，画面上一片空白）。
//
// 判据（跑前写死，一条都不事后加）：
//  F1 起跑：桩检索三篇入库（有卡片才造得出 paper_feedback），面板清单 ≥2 行。
//  F2 点之前，右栏不在记忆页 ⇒ 面板行数为 0（否则"跳过去了"这个读数没有起点）。
//  F3 召回清单里至少一颗「看这一条」，且它带 data-event-id（库里的行 id，不是文本）。
//  F4 点下去之后：面板出现，且 [data-testid=memory-focus] 恰好 1 个。
//  F5 身份对账：被高亮那一行的 id（从 mem-source-<id> 反查）== 按钮上的 data-event-id；
//     再与 node 侧直接 GET /companion/memory/<pid>/all 的那一行对上（三个来源同一条）。
//  F6 画面上真看得见：offsetParent 非空 + getComputedStyle(boxShadow) != none（ring 生效）
//     + 该行的矩形落在视口内（scrollIntoView 生效）。
//  F7 换一颗再点：高亮行跟着换（同一时刻仍只有 1 个高亮）——只有一颗可点时如实记"未量到第二条"。
//  F8 390 档：横向溢出 0 且高亮行仍可见。
// 已知限制（不判红，只登记）：「库里没有这条」那一支（memory-focus-missing）在界面上量不到
//     ——清单只读前 40 条，夹具造不出"第 41 条被召回"，由 tests2 的静态判据覆盖。
//
// 用法：node 输出/scripts/ui_verify_r193_memory_focus.mjs --base http://127.0.0.1:8193 --port 9466 \
//         --outdir code/yanban/docs/screenshots --prefix r193
// 退出码：0 全绿｜2 连不上/没挂载｜3 有判据不成立
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8193";
const cdpPort = argv.port || "9466";
const outdir = argv.outdir || "code/yanban/docs/screenshots";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r193focus-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1600", "about:blank"], { stdio: "ignore" });

let version = null;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); break; }
  catch { await sleep(500); }
}
if (!version) { console.log(`判读：连不上 CDP :${cdpPort} ⇒ RC=2`); edge.kill(); process.exit(2); }
const list0 = await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json();
const page = list0.find(t => t.type === "page");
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
const notes = [];
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "✓" : "🔴"} ${name}${detail ? `｜${detail}` : ""}`);
  if (!ok) fails.push(name);
};
async function shoot(name, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${argv.prefix || "r193"}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
}

const COMPOSER = `input[placeholder^="说说你想研究"]`;
const READ = `(() => {
  const jumpers = Array.from(document.querySelectorAll('[data-testid^="used-memory-jump-"]')).map(b => ({
    testid: b.getAttribute("data-testid"),
    eid: b.getAttribute("data-event-id"),
    visible: b.offsetParent !== null }));
  const rows = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]')).map(el => {
    const m = /mem-source-(\\d+)$/.exec(el.getAttribute("data-testid") || "");
    const card = el.closest("div.rounded-lg");
    return { id: m ? Number(m[1]) : null, hasFocus: card ? card.getAttribute("data-testid") === "memory-focus" : false };
  });
  const focus = document.querySelector('[data-testid="memory-focus"]');
  let fx = null;
  if (focus) {
    const cs = getComputedStyle(focus), r = focus.getBoundingClientRect();
    fx = { inDom: 1, visible: focus.offsetParent !== null, shadow: cs.boxShadow.slice(0, 40),
      top: Math.round(r.top), bottom: Math.round(r.bottom), vh: window.innerHeight };
    const src = focus.querySelector('[data-testid^="mem-source-"]');
    const mm = src ? /mem-source-(\\d+)$/.exec(src.getAttribute("data-testid")) : null;
    fx.rowId = mm ? Number(mm[1]) : null;
  }
  const miss = document.querySelector('[data-testid="memory-focus-missing"]');
  return { jumpers, rows, fx, miss: !!miss,
    cards: document.querySelectorAll('[id^="paper-"]').length,
    summary: !!Array.from(document.querySelectorAll("summary")).find(s => /参考了/.test(s.textContent || "")),
    overflowX: document.documentElement.scrollWidth - window.innerWidth }; })()`;

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }

const typeAndSend = async text => {
  await ev(`(() => { const i = document.querySelector('${COMPOSER}');
    const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
    d.set.call(i, ${JSON.stringify(text)});
    i.dispatchEvent(new Event("input", { bubbles: true }));
    i.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); return 1; })()`);
};
const clickWhere = pred => ev(`(() => { const el = Array.from(document.querySelectorAll("button,summary")).find(${pred});
  if (!el) return 0; el.click(); return 1; })()`);

await typeAndSend("我们实验室在做光伏功率预测，我想找一个还没人做的点");
let s = null;
for (let i = 0; i < 25; i++) { await sleep(800); s = await ev(READ); if (s.cards > 0) break; }
check("F1a 桩检索三篇入了库", s.cards === 3, `cards=${s.cards}`);

// 先在面板里造两条记忆（写库走产品代码），再回来点跳转
await clickWhere(`x => x.textContent === "记忆" && x.offsetParent !== null`);
await sleep(900);
await ev(`(() => { const ins = Array.from(document.querySelectorAll("input"))
    .find(x => /导师只认|记住/.test(x.placeholder || "")); if (!ins) return 0;
  const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
  d.set.call(ins, "我导师只认中文核心期刊"); ins.dispatchEvent(new Event("input", { bubbles: true })); return 1; })()`);
await clickWhere(`x => (x.textContent || "").trim() === "记住"`);
await sleep(1200);
await clickWhere(`x => (x.textContent || "").includes("不感兴趣")`);
await sleep(1200);
await typeAndSend("那按我导师的要求，数据集该用什么？");
for (let i = 0; i < 25; i++) { await sleep(800); s = await ev(READ); if (s.summary) break; }

const pidInfo = await ev(`(() => {
  const e = performance.getEntriesByType("resource").map(x => x.name)
    .filter(n => /\\/companion\\/memory\\/[^/]+\\/all/.test(n));
  const m = e.length ? /\\/companion\\/memory\\/([^/]+)\\/all/.exec(e[0]) : null;
  return { pid: m ? decodeURIComponent(m[1]) : "", asked: e.length }; })()`);
const be = [];
if (pidInfo.pid) {
  const r = await fetch(`${base}/companion/memory/${pidInfo.pid}/all`);
  const j = r.ok ? await r.json() : {};
  for (const m of (j.memories || [])) be.push({ id: m.id, kind: m.kind, tag: m.tag, text: m.text });
}
check("F1b 面板清单里至少两行（后端侧数）", be.length >= 2, `后端 ${be.length} 行 pid=${pidInfo.pid}`);

// 回到对话页：把右栏切走（论文 tab），确认"点之前没有高亮行"
// 🔴 两处仪器自错都留在这里（都是我的仪器，不是产品）：
//    ① 首跑按 textContent === "论文" 点，实际那颗写着「论文 3」（带计数），点了个寂寞；
//    ② 2.x 跑按 /^论文/ 点是点到了，但没证明"点之前确实停在记忆页"⇒ 起点仍然没有。
//    现在的做法：先读"当前哪颗 tab 是 active"（active 就是 class 里带 bg-primary-600 的那颗），
//    确认停在记忆页，再点「论文…」，然后要求面板一行都没有。
const tabLabel = sel => ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
  .find(x => /^(论文|知识库|记忆|导图)/.test((x.textContent || "").trim()) && ${sel});
  return b ? (b.textContent || "").replace(/\\s+/g, " ").trim() : null; })()`);
const activeTab = () => tabLabel("/bg-primary-600/.test(x.className)");
const at = await activeTab();
check("F2a 起点确实在记忆页（active 那颗是「记忆…」）", !!at && /^记忆/.test(at), `active="${at}"`);
await ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
  .find(x => /^论文/.test((x.textContent || "").trim()) && !/bg-primary-600/.test(x.className) && x.offsetParent !== null);
  if (!b) return 0; b.click(); return 1; })()`);
await sleep(900);
const before = await ev(READ);
const nowTab = await activeTab();
check("F2b 切到论文页后：面板一行都没有、也没有高亮",
  /^论文/.test(nowTab || "") && before.rows.length === 0 && !before.fx,
  `active="${nowTab}" 行=${before.rows.length} 高亮=${before.fx ? "有" : "无"}`);

// 打开召回清单（<details> 默认收起：DOM 读得到不等于看得见）
await clickWhere(`x => x.tagName === "SUMMARY" && /参考了/.test(x.textContent || "")`);
await sleep(700);
const opened = await ev(READ);
const cands = opened.jumpers.filter(j => j.visible && j.eid && /^\d+$/.test(j.eid));
check("F3 召回清单里有「看这一条」且带 data-event-id（画面上可见）",
  cands.length >= 1, `按钮=${opened.jumpers.length} 可见且带 id=${cands.length}`);
if (!cands.length) { console.log("判读：没有可点的跳转按钮 ⇒ 后面几条无从判（RC=3）"); edge.kill(); ws.close(); process.exit(3); }

const inPanel = new Set(be.map(r => r.id));
check("F3b 那颗按钮带的 id 确实在后端清单里（不是界面自己造的）",
  cands.every(j => inPanel.has(Number(j.eid))), `ids=${cands.map(j => j.eid).join(",")}`);

const target = cands[0];
await ev(`(() => { const b = document.querySelector('[data-testid="${target.testid}"]'); if (b) b.click(); return 1; })()`);
await sleep(1400);
let a = await ev(READ);
check("F4 点下去：右栏到了记忆页，且高亮行恰好 1 个",
  a.rows.length >= 2 && a.rows.filter(r => r.hasFocus).length === 1 && !!a.fx,
  `行=${a.rows.length} 高亮=${a.rows.filter(r => r.hasFocus).length}`);
check("F5 高亮那一行的 id == 按钮带的 event_id == 后端清单里的那一行",
  !!a.fx && a.fx.rowId === Number(target.eid) && inPanel.has(Number(target.eid)),
  `屏上行 id=${a.fx ? a.fx.rowId : "—"} 点的=${target.eid}`);
check("F6a 高亮行画在屏幕上（offsetParent 非空）", !!a.fx && a.fx.visible === true, `visible=${a.fx && a.fx.visible}`);
check("F6b 高亮是算出来的样式（boxShadow 非 none），不是我眼睛看着像",
  !!a.fx && a.fx.shadow && a.fx.shadow !== "none", `boxShadow="${(a.fx && a.fx.shadow) || ""}"`);
check("F6c 该行滚进了视口（scrollIntoView 生效）",
  !!a.fx && a.fx.top >= 0 && a.fx.bottom <= a.fx.vh + 4, `top=${a.fx && a.fx.top} bottom=${a.fx && a.fx.bottom} vh=${a.fx && a.fx.vh}`);
await shoot("focus_1280", 1280, 1600);

if (cands.length >= 2) {
  const t2 = cands[1];
  await ev(`(() => { const b = document.querySelector('[data-testid="${t2.testid}"]'); if (b) b.click(); return 1; })()`);
  await sleep(1200);
  const b2 = await ev(READ);
  check("F7 换一颗点：高亮跟着换，且同一时刻仍只有 1 个",
    !!b2.fx && b2.fx.rowId === Number(t2.eid) && b2.rows.filter(r => r.hasFocus).length === 1,
    `新行 id=${b2.fx && b2.fx.rowId} 应为 ${t2.eid}`);
} else notes.push("F7 未量到：召回清单里只有一颗可跳转的按钮");

await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await sleep(800);
// 🔴 二跑这里也红过一次，红的是仪器：我把「收起面板」当成"打开抽屉"点了 ⇒ 自己把面板藏了再判"看不见"。
//    现在：先看是不是已经看得见；看不见才去点 tab（永不点「收起面板」）。
//    三跑读数：390 档根本没有「记忆」这颗 tab（tab 条收进了抽屉），可见的是「论文·知识库」这颗开抽屉的钮
//    ⇒ 要判"高亮行在窄屏上还看得见"，得先点它把抽屉拉开（绝不点「收起面板」）。
const vis390 = await ev(`(() => Array.from(document.querySelectorAll("button"))
  .filter(b => b.offsetParent !== null).map(b => (b.textContent || "").replace(/\\s+/g, " ").trim())
  .filter(t => t && t.length <= 14).slice(0, 24))()`);
console.log(`  390 可见按钮：${JSON.stringify(vis390)}`);
let pre390 = await ev(READ);
let acted = "本来就可见";
if (!pre390.fx || pre390.fx.visible !== true) {
  const hit = await ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
    .find(x => x.offsetParent !== null && /^(论文·知识库|记忆)/.test((x.textContent || "").trim()));
    if (!b) return "none"; b.click(); return (b.textContent || "").replace(/\\s+/g, " ").trim(); })()`);
  acted = `点了"${hit}"`;
  await sleep(1400);
  pre390 = await ev(READ);
}
check("F8 390 档：高亮行仍可见且横向溢出 0",
  !!pre390.fx && pre390.fx.visible === true && pre390.overflowX === 0,
  `${acted} 可见=${pre390.fx && pre390.fx.visible} 溢出=${pre390.overflowX} 按钮数=${vis390.length}`);
await shoot("focus_390", 390, 844);

for (const n of notes) console.log(`  记：${n}`);
console.log("  已知限制：memory-focus-missing（库里没这条）那一支界面上量不到，由 tests2 静态判据覆盖");
console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
edge.kill(); ws.close();
process.exit(fails.length ? 3 : 0);
