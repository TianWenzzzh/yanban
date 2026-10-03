// 轮 265 呈现面：「点了『看这一条』但那条不在清单里」这一支，屏上到底有没有一句话告诉学生。
//
// 出处＝v24 接棒件 §2 预登记的轮 265 Step 1（S1＋S2）。为什么要这一跑：
//   轮 263/264 量的是**命中那一支**（焦点行画出来了、窄屏被裁）；同一支链的另一面——`MemoryPanel.tsx:145-149`
//   的 `data-testid="memory-focus-missing"`——至今没有任何屏面读数（轮 263 天花板⑥留下的那格）。
//   而 S3（`输出/scripts/probe_r265_jump_constructability.py`，`S3_RC=3`，留档 `输出/_logs/r265_s3_probe2.log`）
//   现读到：本地种群 17 项目里**没有一个**项目的跳转目标落在 40 条窗口外 ⇒ 这一支**不可自然构造**，
//   只能按产品自己的机制（召回 `retriever.py:59` 取 100 条 vs 面板 `router.py:493` 取 40 条）造数据状态
//   （夹具＝`输出/scripts/ui_state_missing_server_r265.py`：三旧一窗内二新＋45 条填充，全部只落在副本上）。
//   🔴 本轮零产品代码、零真检索（只桩 `engine.search_for_intent` 止检索）、零真模型调用（`LLM_MOCK=1`）、
//   桩只有 `prepare_context` 的 pid 一处；被跟踪库由仪器自己回读 sha256 对账（M9）。
//
// 预登记判据（跑之前写死；红了只能改**测量**并把理由追加在这里，判据实质不许放宽）
//   M0 不碰浏览器的自检在 spawn(EDGE) 之前：宽度只允 390／1280；handoff 在场且里面有
//      `outside_ids`/`inside_ids` 两组（缺任何一组＝夹具没造出两态）；图名不存在（不覆盖旧图）。
//   M0b 注入源码**页面侧编译自证**（只编不跑）。
//   M1 视口在**聊天之前**就定好＋非零几何自证（聊天输入框 rect 有高度）；窄屏臂另加前提自证：
//      右栏默认收起 ⇒ 清单盒子 clientH 必须为 0（拿不到 0＝我没打在窄屏那一支）。
//   M2 聊天框接线自证（值写进去、发送按钮由 disabled 翻可用）。
//   M3 两态构造自证：展开「研伴这轮参考了」→ 屏上跳转按钮的 `data-event-id` 集合里
//      必须**同时**存在「不在清单窗口内」与「在窗口内」两种目标，且清单已加载（rowCount>0）。
//      缺任何一种 ⇒ RC=2（这是夹具/落点问题，**不许读成"屏上没有这句话"**）。
//   M4 🔴 主读数（缺失那一趟，不判退出码）：点掉一颗「窗口外」的「看这一条」之后，量
//      `[data-testid="memory-focus-missing"]` 的**颗数与整句文本**，并与 `MemoryPanel.tsx:147`
//      那句源码文案比对（不等就打印申报，不当判红）。
//   M5 🔴 牙甲（互斥·缺失态）：那一趟焦点行必须 **0 颗**、缺失提示必须 **恰好 1 颗**；
//      且同屏必须能读到"面板真的画出来了"的旁证（`系统记得的 N 条` 那一行在 DOM 里）——
//      没有旁证就不许把"提示 0 颗"读成"屏上没这句话"（零几何空真那一族）。
//   M6 🔴 牙乙（互斥·正向对照）：紧接着换点一颗「窗口内」的 → 焦点行必须 **1 颗**、缺失提示必须 **0 颗**。
//      拿不到就说明定位器被我改坏了或提示是不随状态的东西 ⇒ 甲那一半同时作废。
//   M7 窄屏补救与可见性：390 臂抽屉默认收起 ⇒ 开抽屉（点「论文·知识库」）之后再量提示 rect 是否
//      完整落在视口内；1280 臂这一档**跳过并申报**（本来就非零几何）。
//   M8 出图并亲眼看：每臂两张（缺失态、命中态），命名 `r265{m,n}_missing_<w>.png`／`r265{m,n}_hit_<w>.png`。
//   M9 只读自证：仪器自己回读被跟踪库 sha256[:16]，必须与 handoff 里的 `tracked_sha16_before` 逐字相等。
// 🔴 判线（跑前写死，两种结果都不许动 `MemoryPanel.tsx`/`Companion.tsx`/`router.py`，不许当场改 CSS）：
//    缺失态屏上**没有任何**一句话（只画默认清单，且有 M5 的旁证）⇒ 记为诚实性/呈现轴一条**未修**并登记未决，
//      把"产品知道目标不在清单里却不告诉学生"写进台账；
//    有一句话 ⇒ 记"这一支已证"，并把未决 43 处置③「认它合格」的代价按**两态**重报
//      （被裁那一支 vs 有明确提示的这一支不是同一件事）。
// 退出码：0 读数成立（M4 两种结局都算成立）／2 构造不出两态、非零几何不过、两颗牙没咬住、M9 不等。
// 用法（逐字，两臂各一条，先各起一份夹具服务）：
//   PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_state_missing_server_r265.py --tag r265m --port 8231
//   node 输出/scripts/ui_verify_r265_missing_on_screen.mjs --base http://127.0.0.1:8231 --port 9751 --prefix r265m --width 1280
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { createHash } from "node:crypto";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8231";
const cdpPort = argv.port || "9751";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r265m";
const WIDTH = parseInt(argv.width || "1280", 10);
const HEIGHT = 1400;
const ROOT = "E:/AIC智能体迁移包";
const HANDOFF = path.join(ROOT, `输出/_scratch/${prefix}_handoff.json`);
const TRK = path.join(ROOT, "code/yanban/data/yanban.db");
const NOTE_PH = "例如：我导师只认中文核心期刊";
const CHAT_PH = "说说你想研究什么…";
const TOKEN = "紫色香蕉光谱";
const CHAT_TEXT = `${TOKEN}这个方向我还没看完，再帮我补几篇`;
const SRC_HINT = "这条不在当前清单里";       // MemoryPanel.tsx:147 那句的开头一截
const HEAD_TXT = "系统记得的";               // MemoryPanel.tsx:140 那一行＝"面板画出来了"的旁证

const sha16 = p => createHash("sha256").update(readFileSync(p)).digest("hex").slice(0, 16);

// ---- M0 ----
{
  const bad = [];
  if (WIDTH !== 390 && WIDTH !== 1280) bad.push(`宽度只允 390／1280，收到 ${WIDTH}`);
  if (!existsSync(HANDOFF)) bad.push(`handoff 不在盘上：${HANDOFF}（夹具服务没起或 --tag 与 --prefix 不同名）`);
  for (const f of ["missing", "hit"])
    if (existsSync(path.join(outdir, `${prefix}_${f}_${WIDTH}.png`))) bad.push(`图名已存在，会覆盖旧图：${f}_${WIDTH}.png`);
  if (bad.length) { console.log(`判读：M0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log("✓ M0 纯字符串自检 + handoff 在场 + 不覆盖旧图（在 spawn 之前）");
}
const H = JSON.parse(readFileSync(HANDOFF, "utf-8"));
const OUTS = (H.outside_ids || []).map(Number), INS = (H.inside_ids || []).map(Number);
if (!H.target || OUTS.length === 0 || INS.length === 0) {
  console.log(`判读：M0 不过 ⇒ RC=2｜handoff 里两态 id 不齐：outside=${JSON.stringify(H.outside_ids)} inside=${JSON.stringify(H.inside_ids)}`);
  process.exit(2);
}
console.log(`  handoff：TARGET=${H.target}｜窗口外 id=${JSON.stringify(OUTS)}｜窗口内 id=${JSON.stringify(INS)}｜副本=${H.copy}`);

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }
const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r265-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`, `--user-data-dir=${profile}`,
  "--disable-gpu", "--hide-scrollbars", "--no-first-run", `--window-size=${WIDTH},${HEIGHT}`, "about:blank"],
  { stdio: "ignore" });
let version = null;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); break; }
  catch { await sleep(500); }
}
if (!version) { console.log(`判读：连不上 CDP :${cdpPort} ⇒ RC=2`); edge.kill(); process.exit(2); }
const list = await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json();
const ws = new WebSocket(list.find(t => t.type === "page").webSocketDebuggerUrl);
let id = 0; const pending = new Map();
const send = (method, params = {}) => new Promise((res, rej) => {
  const mid = ++id; pending.set(mid, { res, rej }); ws.send(JSON.stringify({ id: mid, method, params }));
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
const dump = o => writeFileSync(path.join(ROOT, `输出/_scratch/${prefix}_state.json`), JSON.stringify(o, null, 2), "utf-8");
const die = async msg => {
  console.log(`判读：${msg} ⇒ RC=2（读数作废）`);
  dump({ aborted: msg, width: WIDTH, fails, handoff: H });
  edge.kill(); process.exit(2);
};

// 一次 evaluate 取全套（🔴 注入源码：不许反引号，正则里的反斜杠一律双写）
const READ = `(() => {
  const qa = s => Array.from(document.querySelectorAll(s));
  const src = qa('[data-testid^="mem-source-"]');
  const uniq = []; const seen = new Set();
  for (const n of src) { const r = n.closest("div.rounded-lg") || n.parentElement; if (r && !seen.has(r)) { seen.add(r); uniq.push(r); } }
  const box = uniq.length ? uniq[0].closest("div.overflow-y-auto") : null;
  const rect = n => { const b = n.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height) }; };
  const cs = n => { const c = getComputedStyle(n); return { maxH: c.maxHeight, disp: c.display }; };
  const hint = document.querySelector('[data-testid="memory-focus-missing"]');
  const frow = document.querySelector('[data-testid="memory-focus"]');
  const um = qa("details").find(d => ((d.querySelector("summary") || {}).textContent || "").trim().startsWith("研伴这轮参考了"));
  const drawer = qa("button").find(x => ["论文·知识库", "收起面板"].includes((x.textContent || "").trim()));
  const chatBox = document.querySelector('input[placeholder=${JSON.stringify(CHAT_PH)}]');
  const noteBox = document.querySelector('input[placeholder=${JSON.stringify(NOTE_PH)}]');
  // M5 旁证：面板标题那一行（MemoryPanel.tsx:140）在不在 DOM 里——没有它就不许把"提示 0 颗"读成"屏上没这句话"
  const head = qa("span").find(x => (x.textContent || "").trim().startsWith(${JSON.stringify(HEAD_TXT)}));
  return {
    innerW: window.innerWidth, innerH: window.innerHeight,
    chatRect: chatBox ? rect(chatBox) : null,
    noteRect: noteBox ? rect(noteBox) : null,
    rowCount: uniq.length,
    rowIds: uniq.map(r => { const s = r.querySelector('[data-testid^="mem-source-"]');
      const t = s ? s.getAttribute("data-testid") : "";
      return t.indexOf("mem-source-") === 0 ? parseInt(t.replace("mem-source-", ""), 10) : null; }),
    hasBox: !!box,
    box: box ? { ...cs(box), clientH: Math.round(box.clientHeight), scrollH: Math.round(box.scrollHeight),
                 scrollTop: Math.round(box.scrollTop), rect: rect(box) } : null,
    headPresent: !!head, headText: head ? (head.textContent || "").trim().slice(0, 40) : null,
    focusN: qa('[data-testid="memory-focus"]').length,
    focusRect: frow ? rect(frow) : null,
    missingN: qa('[data-testid="memory-focus-missing"]').length,
    missingText: hint ? (hint.textContent || "").trim() : null,
    missingRect: hint ? rect(hint) : null,
    umFound: !!um, umOpen: um ? !!um.open : null,
    jumpIds: qa('[data-testid^="used-memory-jump-"]').map(b => parseInt(b.getAttribute("data-event-id"), 10)),
    drawerLabel: drawer ? (drawer.textContent || "").trim() : null,
    drawerVisible: drawer ? Math.round(drawer.getBoundingClientRect().height) > 0 : false
  };
})()`;

try { new Function("return " + READ); note("✓ M0b 注入源码页面侧编译自证（只编不跑）"); }
catch (e) { console.log(`判读：M0b 不过：注入源码在页面侧编不过 ⇒ RC=2：${e.message}`); process.exit(2); }

async function setVp(w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(1000);
}
const clickByText = (sel, text) => `(() => { const b = Array.from(document.querySelectorAll(${JSON.stringify(sel)}))
  .find(x => (x.textContent || "").trim() === ${JSON.stringify(text)}); if (b) b.click(); return !!b; })()`;
const clickTab = pre => `(() => { const b = Array.from(document.querySelectorAll("button"))
  .find(x => { const t = (x.textContent || "").trim(); return t === ${JSON.stringify(pre)} || t.startsWith(${JSON.stringify(pre)} + " "); });
  if (b) b.click(); return b ? (b.textContent || "").trim() : null; })()`;
const clickJump = eid => `(() => { const b = Array.from(document.querySelectorAll('[data-testid^="used-memory-jump-"]'))
  .find(x => parseInt(x.getAttribute("data-event-id"), 10) === ${eid}); if (b) b.click(); return !!b; })()`;

// ---- M1 ----
await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
await setVp(WIDTH, HEIGHT);
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`document.querySelectorAll('input[placeholder=${JSON.stringify(CHAT_PH)}]').length === 1`);
  if (mounted) break;
}
if (!mounted) await die("聊天页没挂载（夹具服务没起或 dist 没渲出来）");
const g0 = await ev(READ);
check("M1 视口真的设进去了", g0.innerW === WIDTH, `innerW=${g0.innerW} innerH=${g0.innerH}`);
if (g0.innerW !== WIDTH) await die("视口没生效 ⇒ 量的还是默认宽度");
check("M1 聊天输入框非零几何（整棵树真画出来了）", !!g0.chatRect && g0.chatRect.h > 0, JSON.stringify(g0.chatRect));
if (!g0.chatRect || g0.chatRect.h <= 0) await die("聊天输入框零几何 ⇒ 整棵树没画，不许出结论");
if (WIDTH === 390) {
  check("M1 窄屏前提自证：右栏默认收起 ⇒ 盒子 clientH==0", g0.drawerLabel === "论文·知识库" && (!g0.box || g0.box.clientH === 0),
    `drawerLabel=${JSON.stringify(g0.drawerLabel)}`);
  if (g0.box && g0.box.clientH > 0) await die("窄屏盒子竟然有几何 ⇒ 我没打在抽屉那一支");
}

// ---- M2 ----
const typed = await ev(`(() => {
  const btn = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (!btn) return { err: "没有发送按钮" };
  const wasDisabled = btn.disabled;
  const box = document.querySelector('input[placeholder=${JSON.stringify(CHAT_PH)}]');
  if (!box) return { err: "找不到聊天输入框" };
  box.focus();
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(box, ${JSON.stringify(CHAT_TEXT)});
  box.dispatchEvent(new Event("input", { bubbles: true }));
  return { value: box.value, wasDisabled, nowDisabled: btn.disabled }; })()`);
const wired = !!typed && !typed.err && typed.value === CHAT_TEXT && typed.wasDisabled === true && typed.nowDisabled === false;
check("M2 聊天框接线（值写进去、发送按钮由 disabled 翻可用）", wired, JSON.stringify(typed));
if (!wired) await die("M2 不过：交互通道没接上");
await ev(clickByText("button", "发送"));
let done = false;
for (let i = 0; i < 45; i++) {
  await sleep(1000);
  done = await ev(`!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (done) break;
}
if (!done) await die("对话那一轮 45 秒没结束（夹具的 LLM_MOCK/检索桩没接上）");

let tabLabel = await ev(clickTab("记忆"));
let m1 = null;
for (let i = 0; i < 14; i++) {
  await sleep(900);
  m1 = await ev(READ);
  if (m1 && m1.rowCount > 0) break;
  if (i % 4 === 3) { tabLabel = await ev(clickTab("记忆")); note(`  诊断：第 ${i + 1} 次还没读到清单行，重问一次产品自己的 load()`); }
}
check("M1b 清单在这一跑真进了 DOM（rowCount>0 且面板标题那一行在场）",
  !!m1 && m1.rowCount > 0 && m1.headPresent,
  m1 ? `rowCount=${m1.rowCount} head=${JSON.stringify(m1.headText)} tab=${JSON.stringify(tabLabel)}` : "没读到");
if (!m1 || !m1.rowCount || !m1.headPresent) await die("M1b 不过：清单/面板没画出来 ⇒ 落点不对");

// ---- M3 两态构造自证 ----
await ev(`(() => { const d = Array.from(document.querySelectorAll("details"))
  .find(x => ((x.querySelector("summary") || {}).textContent || "").trim().startsWith("研伴这轮参考了"));
  if (d && !d.open) d.querySelector("summary").click(); return !!d; })()`);
await sleep(700);
const opened = await ev(READ);
check("M3 展开：锁到「研伴这轮参考了」且里面有跳转按钮", !!opened.umFound && opened.umOpen === true && opened.jumpIds.length > 0,
  `umFound=${opened.umFound} umOpen=${opened.umOpen} jumpIds=${JSON.stringify(opened.jumpIds)}`);
if (!opened.umFound || !opened.umOpen) await die("M3 不过：那颗 details 不在或打不开");
const onPanel = new Set((opened.rowIds || []).filter(x => typeof x === "number"));
const jumpOut = (opened.jumpIds || []).filter(x => typeof x === "number" && !onPanel.has(x));
const jumpIn = (opened.jumpIds || []).filter(x => typeof x === "number" && onPanel.has(x));
check("M3 两态齐备：跳转按钮里既有『窗口外』也有『窗口内』的目标", jumpOut.length > 0 && jumpIn.length > 0,
  `屏上行 ${onPanel.size} 条｜按钮 ${JSON.stringify(opened.jumpIds)}｜窗口外 ${JSON.stringify(jumpOut)}｜窗口内 ${JSON.stringify(jumpIn)}`);
if (jumpOut.length === 0) await die("M3 不过：这一跑没有任何一颗跳转按钮的目标落在窗口外 ⇒ 缺失态构造不出来，本轮没有读数（不是「屏上没这句话」）");
if (jumpIn.length === 0) await die("M3 不过：窗口内目标一颗都没有 ⇒ 正向对照（牙乙）没对象");

mkdirSync(outdir, { recursive: true });
async function shoot(tag, m) {
  const file = path.join(outdir, `${prefix}_${tag}_${WIDTH}.png`);
  if (existsSync(file)) await die(`图名已存在，拒绝覆盖：${file}`);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  check(`M8 图落盘：${tag}_${WIDTH}`, bytes > 0, `${file}（${bytes} B）clientH=${m && m.box && m.box.clientH}`);
  return { file, bytes };
}
const inView = m => {
  if (!m.box || m.box.clientH <= 0) return null;
  if (!m.missingRect) return null;
  return m.missingRect.top >= 0 && m.missingRect.bottom <= m.innerH;
};

// ---- M4＋M5 主读数：点一颗「窗口外」的 ----
const pickedOut = jumpOut[0];
await ev(clickJump(pickedOut));
let m2 = null;
for (let i = 0; i < 10; i++) {
  await sleep(900);
  m2 = await ev(READ);
  if (m2 && (m2.missingN > 0 || m2.focusN > 0)) break;
}
note(`  M4 读数（缺失那一趟，点了 event_id=${pickedOut}）：missingN=${m2 && m2.missingN} ` +
     `text=${JSON.stringify(m2 && m2.missingText)} rect=${JSON.stringify(m2 && m2.missingRect)} ` +
     `focusN=${m2 && m2.focusN} rowCount=${m2 && m2.rowCount} head=${JSON.stringify(m2 && m2.headText)}`);
const hintEqSrc = !!m2 && !!m2.missingText && m2.missingText.startsWith(SRC_HINT);
if (m2 && m2.missingN > 0 && !hintEqSrc) note(`  🔴 申报：屏上那句与 MemoryPanel.tsx:147 的开头一截不同形（屏=${JSON.stringify(m2.missingText)} 源=${JSON.stringify(SRC_HINT)}）`);
check("M5 牙甲：缺失那一趟 焦点行 0 颗 ＋ 缺失提示恰好 1 颗 ＋ 旁证（面板标题行）在场",
  !!m2 && m2.focusN === 0 && m2.missingN === 1 && m2.headPresent,
  `focusN=${m2 && m2.focusN} missingN=${m2 && m2.missingN} headPresent=${m2 && m2.headPresent}`);
if (!m2) await die("M5 不过：点完那颗『窗口外』的之后什么都没读到 ⇒ 仪器没接上，不许读成「屏上没这句话」");
if (m2.focusN !== 0) await die("M5 牙甲没咬住：点了窗口外的目标却画出了焦点行 ⇒ 归因作废（focusHit 那一格读反了）");
const shotMissing = await shoot("missing", m2);

// ---- M7 窄屏补救与可见性（宽屏跳过并申报）----
let m3 = null, visMissing = inView(m2), remedied = "skipped", shotMissingOpen = null;
if (WIDTH === 390 && m2.box && m2.box.clientH === 0) {
  await ev(clickByText("button", "论文·知识库"));
  await sleep(900);
  m3 = await ev(READ);
  remedied = m3 && m3.box && m3.box.clientH > 0 ? "opened-drawer" : "no-effect";
  visMissing = inView(m3 || m2);
  check("M7 牙甲·窄屏补救：开抽屉之后盒子 clientH 从 0 变非 0，且提示仍在（不是一开抽屉就没了）",
    remedied === "opened-drawer" && !!m3 && m3.missingN === 1,
    `补救=${remedied} clientH ${m2.box.clientH}→${m3 && m3.box && m3.box.clientH} missingN=${m3 && m3.missingN}`);
  if (remedied !== "opened-drawer") await die("M7 没咬住：抽屉没开或开完还是零几何 ⇒ 尺子没牙");
  // 🔴 跑中追加的一张**测量**（不新增判据）：首跑的窄屏两张里，缺失态那张拍的是"抽屉没开"的聊天面
  //    （`输出/_logs/r265_n_run1.log` 里 rect={0,0,0}），"开完抽屉之后这句话长什么样"没有照片。
  //    补救之后状态仍是缺失态（命中那一趟在它之后），所以这里补拍一张。
  shotMissingOpen = await shoot("missing_open", m3);
} else {
  note(`  M7 在 1280 这一臂**跳过**（盒子本来就非零几何 clientH=${m2.box && m2.box.clientH}）⇒ 跳过已申报，不算通过`);
}

// ---- M6 牙乙：正向对照（换点一颗「窗口内」的）----
const pickedIn = jumpIn[0];
await ev(clickJump(pickedIn));
let m4 = null;
for (let i = 0; i < 10; i++) {
  await sleep(900);
  m4 = await ev(READ);
  if (m4 && m4.focusN === 1) break;
}
check("M6 牙乙：换点一颗『窗口内』的 ⇒ 焦点行 1 颗 ＋ 缺失提示 0 颗（提示随状态走，不是常驻）",
  !!m4 && m4.focusN === 1 && m4.missingN === 0,
  `pickedIn=${pickedIn} focusN=${m4 && m4.focusN} missingN=${m4 && m4.missingN} maxH=${m4 && m4.box && m4.box.maxH}`);
if (!m4 || m4.focusN !== 1) await die("M6 牙乙没咬住：命中态画不出焦点行 ⇒ 定位器被我改坏了，M5 那半同时作废");
const shotHit = await shoot("hit", m4);

const shaNow = sha16(TRK);
check("M9 只读自证：被跟踪库 sha256[:16] 与夹具派生副本之前逐字相等", shaNow === H.tracked_sha16_before,
  `${shaNow} vs ${H.tracked_sha16_before}`);
if (shaNow !== H.tracked_sha16_before) {
  console.log(`判读：M9 不过 ⇒ RC=2（读数作废：这趟碰了被跟踪库）`);
  dump({ aborted: "M9", width: WIDTH, shaNow, handoff: H });
  edge.kill(); process.exit(2);
}

const verdict = m2.missingN === 1 ? "屏上有一句话（这一支已证）" : "屏上没有任何一句话（记未修并登记未决）";
dump({ width: WIDTH, height: HEIGHT, handoff: H, mount: g0, baseline: m1,
       opened: { jumpIds: opened.jumpIds, rowIds: opened.rowIds, drawerLabel: opened.drawerLabel },
       jumpOut, jumpIn, pickedOut, missing: m2, afterRemedy: m3, remedied, visMissing,
       pickedIn, hit: m4, tracked_sha16_after: shaNow, verdict,
       shots: [shotMissing, shotHit] });
note("M8b 原始读数已落 输出/_scratch/" + prefix + "_state.json");
note(`  判线读数：${verdict}｜提示文本=${JSON.stringify(m2.missingText)}｜窄屏补救=${remedied}｜补救后完整落在视口内=${JSON.stringify(visMissing)}`);

edge.kill();
const hard = fails.filter(x => !x.startsWith("M8 图落盘"));
if (hard.length) {
  console.log(`判读：${hard.length} 条自证不成立 ⇒ 读数作废（RC=2）：${hard.join("；")}`);
  process.exit(2);
}
console.log(`判读：R265_RC=0 读数成立｜宽度=${WIDTH}｜缺失提示颗数=${m2.missingN}（命中态那一趟=${m4.missingN}）` +
  `｜焦点行颗数：缺失=${m2.focusN} 命中=${m4.focusN}｜${verdict}｜可见性（补救后）=${JSON.stringify(visMissing)}`);
process.exit(0);
