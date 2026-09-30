// 轮 186 B6 写报告前先讨论（U10）：点「生成综述报告」必须先问两个问题，没答完不许动笔；
// 跳过也要在后端留下"跳过"这个事实。
//
// 用法：node 输出/scripts/ui_verify_r186_brief.mjs --base http://127.0.0.1:8170 --port 9450 \
//         --outdir code/yanban/docs/screenshots --prefix r186
// 退出码：0 = 判据全绿且出图；2 = 连不上/没挂载；3 = 有判据不成立（读数作废，不报喜）
//
// 🔴 判据先写死再跑（这条是本项目的闸门纪律，不是装饰）：
// ① "先问再写"不看 DOM 的有无，看**网络层**：点一次按钮，页面只许发一条 GET .../brief，
//    不许出现 POST /report/{pid}（写报告的那条）。只看 DOM 会被"先写了再补一张卡"骗过去。
// ② "前端不抄问题清单"用后端 JSON 逐串对账：GET /brief 返回的每颗 q.text 与每个 o.label，
//    必须原样出现在屏上（屏上少了就是抄了一份／后端加了选项前端不认）。
// ③ 记账状态（answered / skipped）由 CDP 之外再独立 GET 一遍，不拿前端那份 JSON 给自己作证。
// ④ 分节契约：报告区必须五节 + 「引用论文」齐全（降级骨架同样过，因为闸门在 _finalize 之后）。
// ⑤ 出图三张必须不同时刻：brief 打开态／选了选项态／报告产出态（B5 那次两张同字节＝同一屏拍两遍）。
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8170";
const cdpPort = argv.port || "9450";
const outdir = argv.outdir || "code/yanban/docs/screenshots";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r186brief-"));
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
  if (scrollSel) {
    await ev(`(() => { const el = document.querySelector('${scrollSel}');
      if (el) el.scrollIntoView({ block: "center" }); return 1; })()`);
    await sleep(500);
  }
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${argv.prefix || "r186"}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
}

const COMPOSER = `input[placeholder^="说说你想研究"]`;
const BRIEF = `[data-testid="report-brief"]`;

// 屏面读数：简报卡 + 报告是否已出现（报告那行固定写「N 字 · 依据 M 篇」）
const readScreen = () => ev(`(() => {
  const card = document.querySelector('${BRIEF}');
  const flat = (card ? card.innerText : "").replace(/\\s+/g, " ");
  const body = document.body.innerText.replace(/\\s+/g, " ");
  return {
    hasCard: !!card, text: flat,
    radios: card ? card.querySelectorAll("input[type=radio]").length : 0,
    effects: card ? Array.from(card.querySelectorAll('[data-testid="brief-effect"]')).map(e => e.innerText.replace(/\\s+/g, " ").trim()) : [],
    reportDone: /\\d+ 字 · 依据 \\d+ 篇/.test(body),
    goDisabled: (() => { const b = document.querySelector('[data-testid="brief-go"]'); return b ? !!b.disabled : null; })(),
    note: card ? (flat.match(/已记下这两条|上次你跳过了这两条|这两条还没记/) || [""])[0] : "",
    overflowX: document.documentElement.scrollWidth - window.innerWidth,
  }; })()`);

// 网络层哨兵：把 fetch 包一层，记下 method + URL（"先问再写"只有在这里才判得实）
// 🔴 必须在 Page.navigate **之后**装：导航会换掉整个 window，装在前面那份包装会随旧文档一起被丢掉，
//    于是每条判据都读到 reqs=""——那是仪器没数，不是产品没发请求（轮 185 同族错误）。
const installCounter = () => ev(`(() => { window.__reqs = [];
  if (window.__fetchPatched) return "already";
  const f = window.fetch;
  window.fetch = (...a) => {
    const u = typeof a[0] === "string" ? a[0] : (a[0] && a[0].url) || "";
    window.__reqs.push((a[1] && a[1].method ? a[1].method : "GET") + " " + u.replace(location.origin, ""));
    return f(...a); };
  window.__fetchPatched = 1; return "on"; })()`);

const clickButton = label => ev(`(() => {
  const b = Array.from(document.querySelectorAll("button")).find(x =>
    (x.textContent || "").trim() === ${JSON.stringify(label)});
  if (b) b.click(); return !!b; })()`);

// 按后端给的值选 radio：走 data-testid（选项的"名字"由后端词汇表决定，屏上文字随时可改）。
// 🔴 首跑这里按 `input[value="gap"]` 找不到元素——那颗 radio 当时没有 value 属性，
//    于是"选了两颗"实际上一颗都没选，后面每一条依赖答案的判据都连带红。产品已补上 value。
const choose = (key, value) => ev(`(() => {
  const i = document.querySelector('${BRIEF} [data-testid="brief-opt-${key}-${value}"]');
  if (!i) return "missing"; i.click(); return "clicked:checked=" + i.checked; })()`);
const clicked = r => typeof r === "string" && r.startsWith("clicked");

const beRead = pid => ev(`(async () => {
  const r = await fetch("/companion/report/${pid}/brief");
  if (!r.ok) return { http: r.status };
  const j = await r.json();
  return { http: r.status, answered: j.answered, skipped: j.skipped, recorded: j.recorded,
    answers: j.answers, questions: j.questions.map(q => ({ key: q.key, text: q.text,
      options: q.options.map(o => ({ value: o.value, label: o.label, effect: o.effect })) })) }; })()`);

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }
const counter = await installCounter();
console.log(`  仪器自检：fetch 计数器装在挂载之后的 document 上（${counter}）`);
// 正向对照：自己发一条无害 GET，计数器必须数到 1。没这条，"reqs 是空的"就分不清
// 是产品没发请求，还是仪器压根没接上（轮 185 的 undefined 结果同族）。
const selfcount = await ev(`(async () => { await fetch("/companion/report/000000000000/brief");
  return window.__reqs.length; })()`);
check("仪器正向对照：我自己发的 GET 被计数器数到（计数器装在现役 document 上）", selfcount === 1,
  `selfcount=${selfcount}`);

await ev(`(() => { const i = document.querySelector('${COMPOSER}');
  const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
  d.set.call(i, "我们实验室在做光伏功率预测，我想找一个还没人做的点");
  i.dispatchEvent(new Event("input", { bubbles: true }));
  i.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); return 1; })()`);

const hasButton = () => ev(`Array.from(document.querySelectorAll("button"))
  .some(b => (b.textContent || "").trim() === "生成综述报告")`);
let armed = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  armed = await hasButton();
  if (armed) break;
}
check("对话跑完一轮后，工具条上出现「生成综述报告」这颗键（前提是有一批料）", armed);
const cards = await ev(`document.querySelectorAll('[id^="paper-"]').length`);
check("右面板有论文卡片（简报要挂在这一批料上，不是凭空问）", cards > 0, `cards=${cards}`);
const hasReportLine = () => ev(`/\\d+ 字 · 依据 \\d+ 篇/.test(document.body.innerText.replace(/\\s+/g, " "))`);

const pid = await ev(`(() => {
  const a = document.querySelector("a[download]"); if (!a) return "";
  return decodeURIComponent(new URL(a.getAttribute("href"), location.origin).pathname.split("/")[3] || ""); })()`);
check("从产品自己拼的导出 URL 里读到 project_id", !!pid && pid !== "paper", `pid=${pid}`);

// —— 判据 ①：点一次按钮 = 只发一条 GET .../brief，屏上是问题卡，报告还没开工
await ev(`window.__reqs = []`);
check("点「生成综述报告」（不是直接写）", await clickButton("生成综述报告"));
let opened = null;
for (let i = 0; i < 12; i++) {
  await sleep(600);
  opened = await readScreen();
  if (opened.hasCard) break;
}
const reqs = await ev(`window.__reqs.join(" | ")`);
const onlyBriefGet = /^GET \/companion\/report\/[0-9a-f]{8,}\/brief$/.test(reqs);
const writing = await hasReportLine();
check("这一眼只发了 GET .../brief 一条请求，写报告那条没发出去（先问再写，看网络不看 DOM）",
  opened.hasCard && !writing && onlyBriefGet, `reportDone=${writing}｜reqs=${JSON.stringify(reqs)}`);
check("屏上写着「写之前先定两件事」", /写之前先定两件事/.test(opened.text), `note=${opened.note}`);

// —— 判据 ②：后端 JSON 里每颗问题文本与每个选项 label 都必须在屏上（前端不抄一份）
const be = await beRead(pid);
check("后端 GET /brief：两条问题、每颗 ≥2 选项，且都带 effect",
  be.questions.length === 2 && be.questions.every(q => q.options.length >= 2
    && q.options.every(o => o.effect && o.label)),
  JSON.stringify({ n: be.questions.length, opts: be.questions.map(q => q.options.length) }));
const missing = [];
for (const q of be.questions) {
  if (!opened.text.includes(q.text.replace(/\s+/g, " "))) missing.push("问题:" + q.text);
  for (const o of q.options) {
    if (!opened.text.includes(o.label)) missing.push("选项:" + o.label);
  }
}
check("后端给的每颗问题文本与选项 label 都原样出现在屏上", missing.length === 0,
  missing.length ? `缺=${JSON.stringify(missing)}` : `对账 ${be.questions.length} 问 / ${be.questions.reduce((a, q) => a + q.options.length, 0)} 选项`);
check("初始状态：两条还没记（answered/skipped 都假）",
  opened.note === "这两条还没记" && be.answered === false && be.skipped === false,
  `note=${opened.note} answered=${be.answered} skipped=${be.skipped}`);
check("一条都没选时「按这两条写」按不动（后端对缺答是 400，可点只会给一次失败）",
  opened.goDisabled === true, `goDisabled=${opened.goDisabled}`);
await shoot("brief_open", 1280, 1500, BRIEF);

// —— 判据：选一颗选项，屏上必须显出它自己那条 effect（不改提示词，改的是各节取舍）
const q0 = be.questions[0], q1 = be.questions[1];
const r0 = await choose(q0.key, q0.options[0].value);
await sleep(500);
const half = await readScreen();
check("只答了一颗时「按这两条写」仍按不动（缺答＝后端 400，不许演成「能写」）",
  clicked(r0) && half.effects.length === 1 && half.goDisabled === true,
  `effects=${half.effects.length} goDisabled=${half.goDisabled}`);
const r1 = await choose(q1.key, q1.options[1].value);
await sleep(600);
const picked = await readScreen();
const want0 = "⇒ " + q0.options[0].effect.replace(/\s+/g, " ");
const want1 = "⇒ " + q1.options[1].effect.replace(/\s+/g, " ");
check("选完两颗：出现两条「⇒」，且文字就是后端那条 effect；此时「按这两条写」放开",
  clicked(r0) && clicked(r1) && picked.effects.length === 2
  && picked.effects.includes(want0) && picked.effects.includes(want1)
  && picked.goDisabled === false,
  `clicks=${r0} / ${r1}｜goDisabled=${picked.goDisabled}｜effects=${JSON.stringify(picked.effects)}`);
await shoot("brief_effect", 1280, 1500, BRIEF);

// —— 判据：「先不写」只关卡片，绝不动笔
await ev(`window.__reqs = []`);
await clickButton("先不写");
await sleep(600);
const closed = await readScreen();
const closedReqs = await ev(`window.__reqs.join(" | ")`);
check("「先不写」：卡片关掉、一条请求都不发、报告仍未开工",
  !closed.hasCard && closedReqs === "" && !closed.reportDone, `reqs=${JSON.stringify(closedReqs)}`);

// —— 判据 ③：「按这两条写」→ 后端记的是"回答"（answered=true、skipped=false、answers==所选）
await clickButton("生成综述报告");
for (let i = 0; i < 12; i++) { await sleep(600); if ((await readScreen()).hasCard) break; }
await choose(q0.key, q0.options[0].value);
await choose(q1.key, q1.options[1].value);
await sleep(400);
await ev(`window.__reqs = []`);
await clickButton("按这两条写");
let afterGo = null;
for (let i = 0; i < 40; i++) {
  await sleep(700);
  afterGo = await readScreen();
  if (afterGo.reportDone) break;
}
const goReqs = await ev(`window.__reqs.join(" | ")`);
const beAfter = await beRead(pid);
check("「按这两条写」：先 POST .../brief 再开写（顺序在网络上看得见）",
  /POST \/companion\/report\/[0-9a-f]+\/brief/.test(goReqs) && /report\/[0-9a-f]+\/stream/.test(goReqs)
  && goReqs.indexOf("/brief") < goReqs.indexOf("/stream"), `reqs=${goReqs}`);
check("回答这条路径能出报告", afterGo.reportDone, `reportDone=${afterGo.reportDone}`);
check("后端记账：answered=true、skipped=false、answers 与我点的一致",
  beAfter.answered === true && beAfter.skipped === false
  && beAfter.answers[q0.key] === q0.options[0].value
  && beAfter.answers[q1.key] === q1.options[1].value,
  JSON.stringify({ answered: beAfter.answered, skipped: beAfter.skipped, answers: beAfter.answers }));

// —— 判据 ④：分节契约没被这两个答案弄破
const SECTIONS = ["研究背景与问题", "相关工作分类", "方法对比", "研究空白与可切入方向", "下一步建议"];
const reportText = await ev(`document.body.innerText.replace(/\\s+/g, " ")`);
const noSec = SECTIONS.filter(s => !reportText.includes(s));
check("报告五节齐全（回答这条路径）", noSec.length === 0, noSec.length ? `缺=${JSON.stringify(noSec)}` : "5/5");
check("「引用论文」这一节也在", reportText.includes("引用论文"));
check("降级骨架要如实标注（LLM 是桩，不能假装是模型写的）",
  /降级|未调用 LLM/.test(reportText), "");
await shoot("brief_report", 1280, 1500, null);

// —— 判据：跳过这条路径要留下"跳过"这个事实，而不是演成"学生没要求问"
await clickButton("生成综述报告");
for (let i = 0; i < 12; i++) { await sleep(600); if ((await readScreen()).hasCard) break; }
const reopen = await readScreen();
check("重新打开：上次的答案回填（不是每次从零问起）",
  reopen.note === "已记下这两条" && reopen.effects.length === 2,
  `note=${reopen.note} effects=${reopen.effects.length}`);
await ev(`window.__reqs = []`);
await clickButton("跳过，直接写");
let afterSkip = null;
for (let i = 0; i < 40; i++) {
  await sleep(700);
  afterSkip = await readScreen();
  if (afterSkip.reportDone && !afterSkip.hasCard) break;
}
const beSkipped = await beRead(pid);
check("跳过这条路径也能出报告", afterSkip.reportDone, `reportDone=${afterSkip.reportDone}`);
check("后端记账：skipped=true 且 answered=false（没答就是没答）",
  beSkipped.skipped === true && beSkipped.answered === false
  && Object.keys(beSkipped.answers || {}).length === 0,
  JSON.stringify({ answered: beSkipped.answered, skipped: beSkipped.skipped, answers: beSkipped.answers }));
const skipText = await ev(`document.body.innerText.replace(/\\s+/g, " ")`);
const noSecSkip = SECTIONS.filter(s => !skipText.includes(s));
check("报告五节齐全（跳过这条路径）", noSecSkip.length === 0, noSecSkip.length ? `缺=${JSON.stringify(noSecSkip)}` : "5/5");

const wide = await readScreen();
check("1280 档：横向溢出 0", wide.overflowX === 0, `overflowX=${wide.overflowX}`);
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await sleep(700);
const panelBtn = await ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
  .find(x => /论文 · 知识库|论文·知识库/.test(x.textContent || "")); if (b) { b.click(); return true; } return false; })()`);
await sleep(700);
await clickButton("生成综述报告");
let narrowCard = null;
for (let i = 0; i < 12; i++) { await sleep(600); narrowCard = await readScreen(); if (narrowCard.hasCard) break; }
check("390 档：简报卡在同一屏可见（窄屏不把它挤到看不见的地方）",
  narrowCard.hasCard, `panelBtn=${panelBtn} hasCard=${narrowCard.hasCard}`);
check("390 档：横向溢出 0", narrowCard.overflowX === 0, `overflowX=${narrowCard.overflowX}`);
await shoot("brief_390", 390, 844, BRIEF);

console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
edge.kill();
ws.close();
process.exit(fails.length ? 3 : 0);
