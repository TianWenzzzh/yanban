// 轮 191 记忆面板逐条出处：屏上那行"出处："必须是库里 detail_json 派生出来的，不是前端写死的。
//
// 用法：node 输出/scripts/ui_verify_r191_memory_source.mjs --base http://127.0.0.1:8174 --port 9454 \
//         --outdir code/yanban/docs/screenshots --prefix r191
// 退出码：0 = 判据全绿且出图；2 = 连不上/没挂载；3 = 有判据不成立（读数作废，不报喜）
//
// 🔴 期望值两件事分开做：
//   ① "每行出处文本 == 后端给的那一份" —— DOM 与 HTTP 是两个独立来源，只数 DOM 的话前端写死也能绿；
//   ② tamper：改**临时库**里那一行的 detail_json，屏上必须跟着变、还原后必须跟着回。
//      这一条才是"出处来自库里那一份"的运行层证明（pytest 层只能证明装配只有一处）。
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8174";
const cdpPort = argv.port || "9454";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const PREFIX = argv.prefix || "r191";
const REASON = "R191SENTINEL这条不需要";                 // 走 paper_feedback 的 detail
const NOTE = "R191SENTINEL导师只认中文核心期刊";           // 走 user_note
const NEWTITLE = "Tampered Solar Baseline R191SENTINEL";  // tamper 后的标题

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r191mem-"));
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
  if (scrollSel) await ev(`(() => { const el = document.querySelector('${scrollSel}');
    if (el) el.scrollIntoView({ block: "center" }); return 1; })()`);
  await sleep(500);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${PREFIX}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
}

const COMPOSER = `input[placeholder^="说说你想研究"]`;
const NOTE_INPUT = `input[placeholder^="例如：我导师只认中文核心期刊"]`;

// 一次读回：记忆行清单（id 来自行级 testid）、出处行文本、横向溢出
const readMem = () => ev(`(() => {
  const rows = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]')).map(el => {
    const m = /mem-source-(\\d+)/.exec(el.getAttribute("data-testid"));
    const card = el.closest("div.rounded-lg.border") || el.parentElement;
    const spans = card ? Array.from(card.querySelectorAll("span")) : [];
    const textSpan = spans.length > 1 ? spans[1] : null;
    const btn = card ? Array.from(card.querySelectorAll("button")).map(b => (b.textContent || "").trim()) : [];
    return { id: m ? Number(m[1]) : -1, source: (el.textContent || "").replace(/\\s+/g, " ").trim(),
      rowText: card ? (card.textContent || "").replace(/\\s+/g, " ").trim() : "",
      strike: textSpan ? getComputedStyle(textSpan).textDecorationLine : "",
      btns: btn.join("|"), visible: el.offsetParent !== null };
  });
  const head = Array.from(document.querySelectorAll("div")).find(d => /^系统记得的\\s*\\d+\\s*条/.test((d.textContent || "").trim()));
  return { rows, headText: head ? (head.textContent || "").replace(/\\s+/g, " ").trim().slice(0, 40) : null,
    overflowX: document.documentElement.scrollWidth - window.innerWidth }; })()`);

// 后端侧真值：与 DOM 无关的第二次取数
async function backendMem(pid) {
  const r = await fetch(`${base}/companion/memory/${pid}/all`);
  if (!r.ok) throw new Error(`后端 memory ⇒ ${r.status}`);
  const j = await r.json();
  return j.memories.map(m => ({ id: m.id, kind: m.kind, source: m.source, text: m.text, blocked: m.blocked }));
}
async function probeEvents(pid) {
  const r = await fetch(`${base}/_probe/events?pid=${encodeURIComponent(pid)}`);
  if (!r.ok) throw new Error(`探针 events ⇒ ${r.status}`);
  return (await r.json()).rows;
}
async function post(url, body) {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`${url} ⇒ ${r.status} ${JSON.stringify(j).slice(0, 160)}`);
  return j;
}

const clickWhere = (label, exact) => ev(`(() => {
  const b = Array.from(document.querySelectorAll("button")).find(x => {
    const t = (x.textContent || "").replace(/\\s+/g, " ").trim();
    return ${exact ? `t.startsWith(${JSON.stringify(label)})` : `t.includes(${JSON.stringify(label)})`};
  });
  if (!b) return "none"; b.click(); return (b.textContent || "").replace(/\\s+/g, " ").trim(); })()`);

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }

await ev(`window.prompt = () => ${JSON.stringify(REASON)}; 1`);
await ev(`(() => { const i = document.querySelector('${COMPOSER}');
  const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
  d.set.call(i, "我们实验室在做光伏功率预测，我想找一个还没人做的点");
  i.dispatchEvent(new Event("input", { bubbles: true })); return 1; })()`);
await ev(`(() => { const i = document.querySelector('${COMPOSER}');
  i.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); return 1; })()`);

let cards = 0;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  cards = await ev(`document.querySelectorAll('[id^="paper-"]').length`);
  if (cards > 0) break;
}
check("跑完一轮，桩检索的三篇入了库（有卡片才有 paper_feedback 可测）", cards === 3, `cards=${cards}`);

// 排除一篇 ⇒ events 里多一条带 title 的 paper_feedback
const c1 = await clickWhere("不感兴趣");
check("卡片上有「不感兴趣」并点到了", c1 !== "none", `按钮="${c1}"`);
await sleep(1200);

// 切到记忆 tab
const t1 = await clickWhere("记忆", true);
check("切到「记忆」标签页", t1 !== "none", `按钮="${t1}"`);
let m0 = { rows: [] };
for (let i = 0; i < 12; i++) { await sleep(700); m0 = await readMem(); if (m0.rows.length) break; }
// 面板只在挂载时读一次：如果它恰好在那一轮第一条事件落库之前就挂载了，清单会是空的
// （run3 实测屏=0 而后端=7）。这不是产品缺陷，是仪器抢跑——点一次「刷新」让它重读，再判。
if (!m0.rows.length) {
  const rf = await clickWhere("刷新");
  for (let i = 0; i < 12; i++) { await sleep(700); m0 = await readMem(); if (m0.rows.length) break; }
  console.log(`  仪器重读：点「${rf}」后屏上=${m0.rows.length} 行`);
}

const pidInfo = await ev(`(() => {
  const e = performance.getEntriesByType("resource").map(x => x.name)
    .filter(n => /\\/companion\\/memory\\/[^/]+\\/all/.test(n));
  const m = e.length ? /\\/companion\\/memory\\/([^/?]+)\\/all/.exec(e[0]) : null;
  return { pid: m ? decodeURIComponent(m[1]) : "", asked: e.length }; })()`);
check("面板确实向后端要过记忆清单（不是本地拼的）", !!pidInfo.pid && pidInfo.asked >= 1,
  `pid=${pidInfo.pid} 请求 ${pidInfo.asked} 次`);

const be0 = await backendMem(pidInfo.pid);
check("屏上行数 == 后端条数", m0.rows.length === be0.length, `屏=${m0.rows.length} 后端=${be0.length}`);
const mismatch0 = be0.filter(b => {
  const row = m0.rows.find(r => r.id === b.id);
  return !row || row.source !== `出处：${b.source || "无出处记录"}`;
});
check("逐行对账：屏上出处 == 后端给的那一份（无一行不符）",
  mismatch0.length === 0, `不符 ${mismatch0.length} 行：${JSON.stringify(mismatch0.slice(0, 2))}`);
// 🔴 目视时发现"没被屏蔽的行看起来像被划掉了"，所以把删除线本身也变成判据：
//    屏上的划线态必须与后端 blocked 一一对应，否则界面就在替用户宣布"这条不再引用"。
const strikeBad = be0.filter(b => {
  const row = m0.rows.find(r => r.id === b.id);
  return row && row.strike !== (b.blocked ? "line-through" : "none");
});
check("删除线只出现在后端 blocked=true 的行上（且必须真的读到行，空清单不算通过）",
  strikeBad.length === 0 && m0.rows.length > 0,
  `屏上=${m0.rows.length} 行 不符=${JSON.stringify(strikeBad.map(b => ({ id: b.id, kind: b.kind,
    blocked: b.blocked })))} 划线分布=${JSON.stringify(m0.rows.map(r => [r.id, r.strike]))}`);
check("每一行都有「出处：」前缀且后面不是空/undefined",
  m0.rows.length > 0 && m0.rows.every(r => r.source.startsWith("出处：")
    && r.source.slice(3).trim().length > 0 && !r.source.includes("undefined")),
  `样例=${JSON.stringify(m0.rows.slice(0, 2).map(r => r.source))}`);

const pf = be0.find(b => b.kind === "paper_feedback");
const pfRow = m0.rows.find(r => r.id === (pf && pf.id));
check("论文反馈行的出处带那篇的完整标题（summary 里截到 40 字，这里必须是全文）",
  !!pf && !!pfRow && /你在论文上的标记：《.+》/.test(pfRow.source)
  && pfRow.source.includes("Baseline models for solar output prediction"),
  `出处="${pfRow && pfRow.source}"`);
const sc = be0.find(b => b.kind === "state_change");
check("状态切换行的出处说明是研伴状态机记的（谁写的：系统，不是学生）",
  !!sc && !!m0.rows.find(r => r.id === sc.id && r.source.includes("研伴状态机记的阶段切换")),
  `state_change 行=${sc && sc.id} 出处=${sc && sc.source}`);

await shoot("memory_1280", 1280, 1500, '[data-testid^="mem-source-"]');

// ① 显式笔记 ⇒ 出处=你显式让我记住
await ev(`(() => { const i = document.querySelector('${NOTE_INPUT}');
  const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
  d.set.call(i, ${JSON.stringify(NOTE)});
  i.dispatchEvent(new Event("input", { bubbles: true })); return 1; })()`);
await clickWhere("记住");
await sleep(1200);
let m1 = await readMem();
const be1 = await backendMem(pidInfo.pid);
const noteRow = be1.find(b => b.kind === "user_note" && b.text.includes("R191SENTINEL"));
const noteDom = m1.rows.find(r => r.id === (noteRow && noteRow.id));
check("写下笔记后：那一行进来了，且出处=你显式让我记住",
  !!noteRow && !!noteDom && noteDom.source === "出处：你显式让我记住",
  `后端=${JSON.stringify(noteRow)} 屏上=${JSON.stringify(noteDom && noteDom.source)}`);
check("笔记之后逐行仍与后端一致（新行没把别行的出处弄错）",
  be1.length === m1.rows.length && be1.every(b => {
    const r = m1.rows.find(x => x.id === b.id);
    return r && r.source === `出处：${b.source || "无出处记录"}`; }),
  `屏=${m1.rows.length} 后端=${be1.length}`);

// ② 造一条 detail 为空的行 ⇒ 必须显示"无出处记录"，不许编
await post(`${base}/_probe/seed`, { pid: pidInfo.pid, kind: "decision", summary: "R191NODETAIL选定对比维度：数据集/指标" });
await clickWhere("刷新");
await sleep(1100);
let m2 = await readMem();
const be2 = await backendMem(pidInfo.pid);
const dRow = be2.find(b => b.kind === "decision");
const dDom = m2.rows.find(r => r.id === (dRow && dRow.id));
check("库里没记 detail 的那一行：出处显示「无出处记录」（不是编一句、不是缺行）",
  !!dRow && dRow.source === "" && !!dDom && dDom.source === "出处：无出处记录",
  `后端 source=${JSON.stringify(dRow && dRow.source)} 屏上=${JSON.stringify(dDom && dDom.source)}`);
check("那一条仍然正常列在清单里（空出处≠把它藏起来）",
  !!dDom && dDom.rowText.includes("R191NODETAIL"), `行文本="${dDom && dDom.rowText.slice(0, 60)}"`);
check("造行之后逐行仍与后端一致",
  be2.length === m2.rows.length && be2.every(b => {
    const r = m2.rows.find(x => x.id === b.id);
    return r && r.source === `出处：${b.source || "无出处记录"}`; }),
  `屏=${m2.rows.length} 后端=${be2.length}`);
// 目视时觉得这条 decision 行像被划了删除线，而 m0 那次划线判据里还没有这一行——补一条专门量它。
const strikeBad2 = be2.filter(b => {
  const r = m2.rows.find(x => x.id === b.id);
  return r && r.strike !== (b.blocked ? "line-through" : "none");
});
check("造行后划线态仍与后端 blocked 一一对应（含那条无出处的 decision 行）",
  strikeBad2.length === 0 && !!dDom && dDom.strike === "none",
  `decision 行 strike=${dDom && dDom.strike} blocked=${dRow && dRow.blocked} `
  + `不符=${JSON.stringify(strikeBad2.map(b => [b.id, b.blocked, (m2.rows.find(x => x.id === b.id) || {}).strike]))}`);
await shoot("memory_no_source_1280", 1280, 1500, `[data-testid="mem-source-${dRow ? dRow.id : 0}"]`);

// ③ tamper：改临时库里 paper_feedback 的 title ⇒ 屏上必须跟着变（证明那行是库里派生，不是写死）
const evs = await probeEvents(pidInfo.pid);
const target = evs.find(e => e.kind === "paper_feedback");
const beforeDetail = target.detail_json;
const tp = await post(`${base}/_probe/tamper`, { event_id: target.id, field: "title", value: NEWTITLE });
await clickWhere("刷新");
await sleep(1100);
let m3 = await readMem();
const row3 = m3.rows.find(r => r.id === target.id);
check("改了库里 detail_json.title 之后：屏上出处跟着换成新标题，旧标题不再出现",
  !!row3 && row3.source.includes(NEWTITLE) && !row3.source.includes("Baseline models"),
  `出处="${row3 && row3.source}"`);
const be3 = await backendMem(pidInfo.pid);
check("tamper 后逐行仍与后端一致（屏上没有一行是前端自己编的）",
  be3.length === m3.rows.length && be3.every(b => {
    const r = m3.rows.find(x => x.id === b.id);
    return r && r.source === `出处：${b.source || "无出处记录"}`; }),
  `屏=${m3.rows.length} 后端=${be3.length}`);

// ④ 还原：按原字节写回，屏上必须回到原标题
await post(`${base}/_probe/tamper`, { event_id: target.id, field: "title", value: tp.old_value });
const evs2 = await probeEvents(pidInfo.pid);
const afterDetail = (evs2.find(e => e.id === target.id) || {}).detail_json;
check("还原后库里 detail_json 与改前逐字相同", afterDetail === beforeDetail,
  `改前=${beforeDetail} 改后=${afterDetail}`);
await clickWhere("刷新");
await sleep(1100);
let m4 = await readMem();
const row4 = m4.rows.find(r => r.id === target.id);
check("还原后屏上出处回到原标题，新标题消失",
  !!row4 && row4.source.includes("Baseline models") && !row4.source.includes("R191SENTINEL"),
  `出处="${row4 && row4.source}"`);

// ⑤ 窄屏：拉开抽屉，出处行仍可见且不横向溢出
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await sleep(700);
const drawer = await clickWhere("论文·知识库");
await sleep(900);
const t2 = await clickWhere("记忆", true);
await sleep(900);
const m5 = await readMem();
check("390 档：抽屉拉开后回到记忆页", drawer !== "none" && t2 !== "none", `抽屉="${drawer}" 标签="${t2}"`);
check("390 档：每行出处都可见（offsetParent 非空）且横向溢出 0",
  m5.rows.length > 0 && m5.rows.every(r => r.visible) && m5.overflowX === 0,
  `行数=${m5.rows.length} 溢出=${m5.overflowX}`);
await shoot("memory_390", 390, 844, '[data-testid^="mem-source-"]');

console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
edge.kill();
ws.close();
process.exit(fails.length ? 3 : 0);
