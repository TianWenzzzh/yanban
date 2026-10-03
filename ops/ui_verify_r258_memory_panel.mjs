// 轮 258 呈现面：记忆面板（MemoryPanel）在**现役构建**上把"两条记录"画出来之后，
// 人眼能不能分辨哪两条是同一件事的两次记录——以及那两行除上下顺序外是不是逐字相同。
//
// 为什么要出这张图：本轮第一腿 `probe_r258_panel_surface.py`（PANEL_RC=0，见其文件头）只做到
// 「源码＋接口复算」：渲染段没有折叠/切片/重排、两行的可见字段逐字相同。§0.8 说得很直——
// 只看 DOM/文本层不算验收。未决 41 那句呈现代价要从"看起来重复"写成"学生在面板上拿到两行
// 除顺序外完全不可区分的记录"，就必须有一张**看过的图**。
//
// 夹具服务：`输出/scripts/ui_memory_panel_server_r258.py`（只桩检索，LLM 走产品自带 LLM_MOCK 通道）。
// 🔴 两行同文记录**走学生自己的 UI 通道**造：面板输入框＋「记住」按钮点两次（`POST /memory/{pid}/note`，
//    `companion/api/router.py:470-481`，去重不存在）。没有 SQL、没有直写库、没有伪造时间戳。
//
// 预登记判据（跑之前写死，跑完不改口；红了只能改测量并把理由写在这里）
//   V0 纯字符串自检跑在 spawn(EDGE) **之前**（轮 246 实测：之后 exit(2) 会撞 Windows libuv 断言变 127）。
//   V1 面板真挂载：聊天那一轮结束（「停止」按钮消失）后点「记忆」tab，笔记输入框
//      （placeholder 逐字取 `MemoryPanel.tsx`）在 DOM 里**恰好 1 个**；聊天输入框也恰好 1 个。
//      0 个＝面板没挂上（`projectId` 没被 chat 设进去，见 `Companion.tsx:377/:1405`）；
//      >1 个＝我按文案取集合取重了。两种都 RC=2，不拿"没找到"当"没有"。
//   V2 三条笔记都由面板按钮加进去：每点一次「记住」，标题句「系统记得的 N 条」的 N 必须 +1。
//   V3 主读数：存在**恰好一组**两行，整行 `innerText` 逐字相同、且都含本轮那句笔记原文，
//      两行的 `data-testid`（`mem-source-<id>`，行 id 只在这里露出、人眼看不见）不同。
//   V4 同屏正对照（尺子有牙）：第三句**不同**的笔记所在行 innerText 与那两行都不同，
//      且那两行 innerText 长度 ≥ 12 并含笔记原文 ⇒ 排除"每行都渲染成空/同一个串"造成的假相同。
//      正对照与读数同形 ⇒ RC=2（这把尺没分辨力，任何"不可区分"都不许写）。
//   V5 标题数 == DOM 行数（面板标题句不会比画出来的行多/少）。接口层对账在第一腿 P2甲，两腿独立。
//   V6 两档宽度各一张图：1280×1400 与 390×900；390 档必须先点右栏开关（`lg:hidden` 那颗，
//      文案「论文·知识库」），并断言面板盒子 `offsetWidth > 0`。图字节 > 0，文件名跑前必须不存在（不覆盖旧图）。
//   V7 横向溢出：两档各判 `documentElement.scrollWidth <= innerWidth + 1`；红了写进读数（属呈现事实），不作废。
//   V8 原始读数落 `输出/_scratch/r258_memory_panel.json`。
//
// 退出码：0 = 自证齐且 V3 不成立（屏上可区分，这一格合格）／3 = V3 成立（两行除顺序外不可区分，
//          呈现代价坐实，读数照写）／2 = 夹具没接上、面板没挂载、V2 或 V4 不过（读数作废）
// 用法：PYTHONUTF8=1 起 ui_memory_panel_server_r258.py 8198，再
//   node 输出/scripts/ui_verify_r258_memory_panel.mjs --base http://127.0.0.1:8198 --port 9668 \
//        --outdir code/yanban/docs/screenshots --prefix r258
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8198";
const cdpPort = argv.port || "9668";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r258";
const ROOT = "E:/AIC智能体迁移包";
const CHAT_TEXT = "我想做图神经网络在异常检测里的综述，先帮我找几篇";
const NOTE = "导师只认中文核心期刊，别再给英文来源";
const NOTE_CTRL = "我习惯先看综述再挑三篇精读";
const NOTE_PH = "例如：我导师只认中文核心期刊";
const CHAT_PH = "说说你想研究什么…";

// ---- V0：不碰浏览器的检查先跑完（放在 spawn 之前）----
{
  const bad = [];
  if (!/[一-龥]/.test(CHAT_TEXT) || !/[一-龥]/.test(NOTE)) bad.push("夹具文本不含中文");
  if (NOTE === NOTE_CTRL) bad.push("正对照笔记与主笔记同串（V4 必假）");
  if (NOTE.length < 6 || NOTE_CTRL.length < 6) bad.push("笔记太短，相同/不同不成立");
  if (NOTE_PH.startsWith(CHAT_PH) || CHAT_PH.startsWith(NOTE_PH)) bad.push("两个 placeholder 互为前缀，取重风险");
  for (const f of [`${prefix}_memory_1280.png`, `${prefix}_memory_390.png`])
    if (existsSync(path.join(outdir, f))) bad.push(`图名已存在，会覆盖旧图：${f}`);
  if (bad.length) { console.log(`判读：V0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log("✓ V0 纯字符串自检 + 不覆盖旧图（在 spawn 之前）");
}

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r258mem-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1400", "about:blank"], { stdio: "ignore" });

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
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 300));
  return r.result.value;
};

const fails = [];
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "✓" : "🔴"} ${name}${detail ? `｜${detail}` : ""}`);
  if (!ok) fails.push(name);
};
const note = s => console.log(s);
const die = async msg => {
  console.log(`判读：${msg} ⇒ RC=2（读数作废）`);
  writeFileSync(path.join(ROOT, "输出/_scratch/r258_memory_panel.json"),
    JSON.stringify({ aborted: msg, fails }, null, 2), "utf-8");
  edge.kill(); process.exit(2);
};

async function shoot(name, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(1000);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${prefix}_${name}.png`);
  if (existsSync(file)) await die(`图名已存在，拒绝覆盖：${file}`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  check(`V6 图落盘且字节 > 0：${name}`, bytes > 0, `${file}（${bytes} B）`);
  return file;
}

// 一次把面板上所有"行"读回来：行 = 含 [data-testid^=mem-source-] 的那个祖先 div（源码 :167 那处）。
// 整行 innerText ＝人眼在同一格里看到的全部文字（标签＋正文＋出处＋按钮＋分钟串）。
const ROWS = `(() => {
  const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
  const rows = src.map(n => n.closest("div.rounded-lg") || n.parentElement).filter(Boolean);
  const uniq = []; const seen = new Set();
  for (const r of rows) { if (!seen.has(r)) { seen.add(r); uniq.push(r); } }
  const title = Array.from(document.querySelectorAll("span")).find(s => /^系统记得的 \\d+ 条$/.test((s.innerText || "").trim()));
  const ph = (el) => el.placeholder || "";
  const inputs = Array.from(document.querySelectorAll("input"));
  const box = uniq.length ? uniq[0].closest("div.overflow-y-auto") : null;
  return {
    rowCount: uniq.length,
    titleN: title ? parseInt((title.innerText || "").replace(/\\D/g, ""), 10) : null,
    noteInputs: inputs.filter(i => ph(i) === ${JSON.stringify(NOTE_PH)}).length,
    chatInputs: inputs.filter(i => ph(i) === ${JSON.stringify(CHAT_PH)}).length,
    inputCount: inputs.length,
    boxW: box ? Math.round(box.getBoundingClientRect().width) : null,
    boxScrollW: box ? box.scrollWidth : null,
    overflowX: document.documentElement.scrollWidth - window.innerWidth,
    innerW: window.innerWidth,
    rows: uniq.map((r, i) => {
      const t = (r.innerText || "").replace(/\\r/g, "").trim();
      const b = r.getBoundingClientRect();
      const srcEl = r.querySelector('[data-testid^="mem-source-"]');
      const cs = getComputedStyle(r);
      return { i, text: t, len: t.length, testid: srcEl ? srcEl.getAttribute("data-testid") : null,
               x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height),
               cls: r.className.slice(0, 60), lineHeight: cs.lineHeight, fontSize: cs.fontSize,
               opacity: cs.opacity, display: cs.display, visibility: cs.visibility };
    }) };
})()`;

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`document.querySelectorAll('input[placeholder=${JSON.stringify(CHAT_PH)}]').length === 1`);
  if (mounted) break;
}
if (!mounted) await die("聊天页没挂载（本地夹具服务没起或 dist 没渲出来）");

// ---- 走一次真实对话轮：projectId 只有 chat 的 meta/done 才会设进 React（Companion.tsx:377）----
const typed = await ev(`(() => {
  const btn = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (!btn) return { err: "没有发送按钮" };
  const wasDisabled = btn.disabled;
  const box = document.querySelector('input[placeholder=${JSON.stringify(CHAT_PH)}]');
  if (!box) return { err: "找不到聊天输入框" };
  box.focus();
  const proto = box.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(box, ${JSON.stringify(CHAT_TEXT)});
  box.dispatchEvent(new Event("input", { bubbles: true }));
  return { tag: box.tagName, value: box.value, wasDisabled, nowDisabled: btn.disabled }; })()`);
await sleep(300);
const wired = !!typed && !typed.err && typed.value === CHAT_TEXT &&
  typed.wasDisabled === true && typed.nowDisabled === false;
check("R0 聊天框接线（值写进去了、发送按钮由 disabled 翻成可用）", wired, JSON.stringify(typed));
if (!wired) await die("R0 不过：交互通道没接上（没有 projectId，面板永远不会出现）");
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return !!b; })()`);
let done = false;
for (let i = 0; i < 45; i++) {
  await sleep(1000);
  done = await ev(`!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (done) break;
}
if (!done) await die("聊天那一轮 45 秒还没结束（夹具的 LLM_MOCK/检索桩没接上）");
note("  对话轮已结束 ⇒ 服务端已建项目，React 侧 projectId 该被 meta 设进去了");

// ---- 点「记忆」tab ----
const tabbed = await ev(`(() => {
  const b = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").trim().startsWith("记忆"));
  if (!b) return { err: "没有记忆 tab" }; b.click(); return { text: b.textContent.trim() }; })()`);
note(`  点 tab：${JSON.stringify(tabbed)}`);
let read = null;
for (let i = 0; i < 12; i++) {
  await sleep(900);
  read = await ev(ROWS);
  if (read && read.noteInputs === 1) break;
}
check("V1a 笔记输入框恰好 1 个（＝MemoryPanel 真挂载，projectId 已被 chat 设进去）",
  !!read && read.noteInputs === 1, read ? `noteInputs=${read.noteInputs} chatInputs=${read.chatInputs} inputs=${read.inputCount}` : "没读到");
check("V1b 聊天输入框恰好 1 个（页面两个 input，取重＝仪器认错）",
  !!read && read.chatInputs === 1, read ? `chatInputs=${read.chatInputs}` : "没读到");
if (!read || read.noteInputs !== 1 || read.chatInputs !== 1) {
  const diag = await ev(`JSON.stringify({tabs: Array.from(document.querySelectorAll("button")).map(b => b.textContent.trim()).slice(0, 40),
    ph: Array.from(document.querySelectorAll("input")).map(i => i.placeholder),
    body: (document.body.innerText || "").slice(0, 600)})`);
  note(`  诊断（V1 失败时）：${diag}`);
  await die("V1 不过：面板没挂载或按 placeholder 取重 ⇒ 无从量屏面");
}

// ---- V2：三条笔记都由面板按钮加进去，每条让标题数 +1 ----
async function addNote(txt) {
  const before = (await ev(ROWS)).titleN;
  const r = await ev(`(() => {
    const box = document.querySelector('input[placeholder=${JSON.stringify(NOTE_PH)}]');
    if (!box) return { err: "笔记输入框不见了" };
    box.focus();
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(box, ${JSON.stringify(txt)});
    box.dispatchEvent(new Event("input", { bubbles: true }));
    const btn = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "记住");
    return { hasBtn: !!btn, disabled: btn ? btn.disabled : null }; })()`);
  if (!r || r.err || !r.hasBtn || r.disabled) return { err: JSON.stringify(r), before };
  await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "记住");
    if (b) b.click(); return !!b; })()`);
  for (let i = 0; i < 14; i++) {
    await sleep(900);
    const now = (await ev(ROWS)).titleN;
    if (now === before + 1) return { before, now };
  }
  return { err: "点完「记住」标题数没 +1", before, now: (await ev(ROWS)).titleN };
}
const add1 = await addNote(NOTE);
const add2 = await addNote(NOTE);
const add3 = await addNote(NOTE_CTRL);
note(`  三次「记住」读数：${JSON.stringify([add1, add2, add3])}`);
check("V2 三句笔记都由面板按钮写进去，标题句每次 +1",
  add1.now === add1.before + 1 && add2.now === add2.before + 1 && add3.now === add3.before + 1,
  `${add1.before}→${add1.now}→${add2.now}→${add3.now}`);
if (fails.includes("V2 三句笔记都由面板按钮写进去，标题句每次 +1")) await die("V2 不过：写入通道没接上");

// ---- 1280 档读数 + 出图 ----
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1400, deviceScaleFactor: 1, mobile: false });
await sleep(1200);
const r1280 = await ev(ROWS);
const shot1 = await shoot("memory_1280", 1280, 1400);
check("V7 1280 档无横向溢出", r1280.overflowX <= 1, `scrollWidth-innerWidth=${r1280.overflowX} innerW=${r1280.innerW}`);
check("V5 标题句的 N == DOM 行数", r1280.titleN === r1280.rowCount, `titleN=${r1280.titleN} rowCount=${r1280.rowCount}`);

const byText = new Map();
for (const row of r1280.rows) {
  if (!byText.has(row.text)) byText.set(row.text, []);
  byText.get(row.text).push(row);
}
const dupGroups = Array.from(byText.values()).filter(g => g.length > 1);
const mine = dupGroups.filter(g => g[0].text.includes(NOTE));
note(`  相同组共 ${dupGroups.length} 组｜含本轮笔记的组 ${mine.length} 组｜组大小 ${JSON.stringify(dupGroups.map(g => g.length))}`);
for (const g of dupGroups) {
  note(`    一组 ${g.length} 行：testid ${JSON.stringify(g.map(x => x.testid))} y ${JSON.stringify(g.map(x => x.y))}` +
       ` 宽 ${JSON.stringify(g.map(x => x.w))} 行高 ${JSON.stringify(g.map(x => x.h))}｜整行文字（${g[0].len} 字）：${JSON.stringify(g[0].text)}`);
}

const v3 = mine.length === 1 && mine[0].length === 2 &&
  mine[0][0].testid !== mine[0][1].testid && mine[0].every(x => x.len >= 12 && x.h > 0 && x.w > 0);
check("V3 恰好一组两行整行文字逐字相同、含笔记原文、且 data-testid 不同（库里两条、屏上分不出）",
  v3, mine.length ? `组大小 ${JSON.stringify(mine.map(g => g.length))}｜testid ${JSON.stringify(mine.map(g => g.map(x => x.testid)))}` : "没有含笔记的相同组");

const ctrlRow = r1280.rows.find(x => x.text.includes(NOTE_CTRL));
const v4 = !!ctrlRow && !dupGroups.some(g => g[0].text === ctrlRow.text);
check("V4 同屏正对照：第三句不同笔记所在行与那两行都不同（相同不是" + '"' + "全都一样" + '"' + "读出来的）",
  v4, ctrlRow ? `对照行长 ${ctrlRow.len}` : "没找到对照行");
if (!v4) await die("V4 不过：正对照与读数同形 ⇒ 这把尺没分辨力，任何『不可区分』都不许写");

// ---- 390 档：先点右栏开关（那颗按钮是 lg:hidden，1280 档在 DOM 里但不可见）----
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 900, deviceScaleFactor: 1, mobile: false });
await sleep(1200);
const toggled = await ev(`(() => {
  const b = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").trim().startsWith("论文·知识库"));
  if (!b) return { err: "没有右栏开关按钮" };
  const vis = b.getBoundingClientRect().width > 0;
  if (vis) b.click();
  return { vis, text: b.textContent.trim() }; })()`);
note(`  390 档开右栏：${JSON.stringify(toggled)}`);
let narrow = null;
for (let i = 0; i < 10; i++) {
  await sleep(900);
  narrow = await ev(ROWS);
  if (narrow && narrow.boxW > 0 && narrow.rowCount > 0) break;
}
check("V6b 390 档面板盒子真可见（offsetWidth > 0 且行数读到）",
  !!narrow && narrow.boxW > 0 && narrow.rowCount > 0, JSON.stringify({ boxW: narrow && narrow.boxW, rowCount: narrow && narrow.rowCount }));
const shot2 = await shoot("memory_390", 390, 900);
check("V7 390 档无横向溢出", narrow.overflowX <= 1, `scrollWidth-innerWidth=${narrow.overflowX} innerW=${narrow.innerW} 面板盒 ${narrow.boxW}（盒 scrollW ${narrow.boxScrollW}）`);
const narrowDup = (() => {
  const m = new Map();
  for (const row of narrow.rows) { if (!m.has(row.text)) m.set(row.text, []); m.get(row.text).push(row); }
  return Array.from(m.values()).filter(g => g.length > 1 && g[0].text.includes(NOTE));
})();
check("V3b 窄屏同样成立（含笔记的相同组恰好 1 组两行）",
  narrowDup.length === 1 && narrowDup[0].length === 2, `组数 ${narrowDup.length}`);

writeFileSync(path.join(ROOT, "输出/_scratch/r258_memory_panel.json"),
  JSON.stringify({ base, add: [add1, add2, add3], r1280, narrow, toggled,
    dupGroups: dupGroups.map(g => g.map(x => x.testid)), mineContainsNote: mine.length,
    v3, v4, shots: [shot1, shot2] }, null, 2), "utf-8");
note("V8 原始读数已落 输出/_scratch/r258_memory_panel.json");

edge.kill();
const hard = fails.filter(x => !x.startsWith("V6 图落盘") && !x.startsWith("V7") && !x.startsWith("V3"));
if (hard.length) {
  console.log(`判读：${hard.length} 条自证不成立 ⇒ 读数作废（RC=2）：${hard.join("；")}`);
  process.exit(2);
}
if (v3) {
  console.log(`判读：V3 成立 ⇒ RC=3（面板上两行整行文字逐字相同、只有库里的 data-testid 不同；` +
    `呈现代价坐实，读数照写。图：${shot1}、${shot2}）`);
  process.exit(3);
}
console.log(`判读：V3 不成立且自证齐 ⇒ RC=0（屏上可区分，这一格合格。图：${shot1}、${shot2}）`);
