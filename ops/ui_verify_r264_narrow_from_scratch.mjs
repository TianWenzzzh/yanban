// 轮 264 呈现面：**从头就在窄屏上**点「看这一条」，那一行到底看不看得见。
//
// 出处＝v23 接棒件 §2 预登记的轮 264 Step 1。为什么要这一跑：
//   轮 205 的原始缺陷是「窄屏点完跳转，高亮行贴在视口下沿」，轮 206 的修法＝命中态不打帽＋由外层滚；
//   但轮 206 线上那一跑是**宽屏点完再改窄**，轮 263 的 390 那张也是**点完再改窄**（量的是"改窗口后没重摆"）。
//   ⇒ 「学生一开始就在 390 上点这一颗」这一格至今没有读数。本轮就补这一格，且**只补这一格**。
// 夹具＝`输出/scripts/ui_state_pair_server_r259.py --tag r264w --pair-index 0 --port ...`（宽屏臂）
//        与 `--tag r264n`（窄屏臂）——**两臂各起一份独立副本、各只跑一趟**，
//        排掉"同一副本连跑几轮，召回内容跟着漂"这个混淆（轮 263 的 run5 就是这么废的）。
//        零真检索（只桩 prepare_context 的 pid 一处）、零真模型调用（LLM_MOCK）、零产品代码改动。
//
// 预登记判据（跑之前写死；红了只能改**测量**并把理由追加在这里，判据实质不许放宽）
//   N0 不碰浏览器的自检在 spawn(EDGE) 之前：宽度只允 390／1280；注入源码**页面侧编译自证**（只编不跑）；图名不存在。
//   N1 视口在**聊天之前**就定好（这是本轮的全部要点）＋非零几何自证：聊天输入框 rect 必须有高度。
//      🔴 窄屏臂还要一条前提自证：右栏默认收起 ⇒ 盒子 clientH 必须为 0（拿不到 0 就说明我没打在窄屏那一支）。
//   N2 聊天框接线自证（值写进去、发送按钮由 disabled 翻可用）。
//   N3 命中态构造自证：按文案锁「研伴这轮参考了」那颗 details 展开 → 挑一颗 data-event-id 真在清单里的
//      「看这一条」点下去 → `[data-testid="memory-focus"]` 恰好 1 颗、computed max-height 是 `none`。
//      拿不到 ⇒ 落点不对，RC=2（**不许把"没构造出来"读成"看不见"**）。
//   N4 🔴 **主读数（不判退出码）**：补救前焦点行是否完整落在视口内。窄屏臂补救前盒子 clientH==0 ⇒
//      这一档 vis=null（"看不见"与"整棵子树没画"是两回事，不许合成一句）。
//   N5 🔴 牙甲：补救（点「论文·知识库」开抽屉）之后盒子 clientH 必须从 0 变成非 0（宽屏臂这一档跳过，
//      但跳过要申报）；且补救前后 focusN 都是 1（跳转真的生效，不是白点）。
//   N6 🔴 牙乙（正向对照）：宽屏臂补救前就该是非零几何（同一份仪器在两档必须读出**不同形**，
//      两档同形说明我没真的把视口设进去）。
//   N7 出口（🔴 首跑更正③把这一格拆成两条，理由见代码里那段）：N7b＝会话内切 tab 再切回，命中态跟不跟过去
//      （**读数两支都算成立，不判退出码**）；N7a＝刷新之后面板整块不挂载（`Companion.tsx:1405` 要 projectId，
//      刷新把它带走了）⇒ 旧那句"唯一出口是刷新"要按此收窄，focusN==0 在这里是空真、不算帽子回来了。
//   N8 出图并亲眼看：补救前一张、补救后一张（两档各两张，一次跑一张臂）。
//   N9 原始读数落 `输出/_scratch/<prefix>_state.json`。
// 🔴 判线（跑前写死，两种结果都不许动 `MemoryPanel.tsx`/`Companion.tsx`）：
//    窄屏从头点、焦点行落在视口外（或整棵面板没画出来）⇒ 轮 206 的修复只覆盖了它自己那一档，
//      登记为**未修**并把三条处置（点跳转时同时展开抽屉／跳完再滚外层一次／认它合格）交回拍板；
//    看得见 ⇒ 记「窄屏从头点这一格已证」，未决 41 的两态代价里补一句「命中态两档都完整可见」。
// 退出码：0 读数成立（N4 两种结局都算成立）／2 落点不对、非零几何不过、两颗牙没咬住、两档同形。
// 用法（逐字，两臂各一条）：
//   PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_state_pair_server_r259.py --tag r264w --pair-index 0 --port 8221
//   node 输出/scripts/ui_verify_r264_narrow_from_scratch.mjs --base http://127.0.0.1:8221 --port 9741 --prefix r264w --width 1280
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8221";
const cdpPort = argv.port || "9741";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r264w";
const WIDTH = parseInt(argv.width || "1280", 10);
const HEIGHT = 1400;
const ROOT = "E:/AIC智能体迁移包";
const HANDOFF = path.join(ROOT, `输出/_scratch/${prefix}_handoff.json`);
const NOTE_PH = "例如：我导师只认中文核心期刊";
const CHAT_PH = "说说你想研究什么…";
const CHAT_TEXT = "这个方向我还想再看一下，帮我补充几篇";
const VH_FRAC = 0.46;                    // 出处＝MemoryPanel.tsx:154（轮 262 实测比值恒 0.46）
const TOL = 1.5;

// ---- N0 ----
{
  const bad = [];
  if (WIDTH !== 390 && WIDTH !== 1280) bad.push(`宽度只允 390／1280，收到 ${WIDTH}`);
  if (!/[一-龥]/.test(CHAT_TEXT)) bad.push("夹具文本不含中文");
  if (!existsSync(HANDOFF)) bad.push(`handoff 不在盘上：${HANDOFF}（服务没起或 --tag 与 --prefix 不同名）`);
  for (const f of [`${prefix}_before_${WIDTH}.png`, `${prefix}_after_${WIDTH}.png`])
    if (existsSync(path.join(outdir, f))) bad.push(`图名已存在，会覆盖旧图：${f}`);
  if (bad.length) { console.log(`判读：N0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log("✓ N0 纯字符串自检 + handoff 在场 + 不覆盖旧图（在 spawn 之前）");
}
const H = JSON.parse(readFileSync(HANDOFF, "utf-8"));
const IDS = (H.target_state_change_ids || []).map(Number);
if (IDS.length < 2 || !H.target) {
  console.log(`判读：N0 不过 ⇒ RC=2｜handoff 里那两枚行 id 不齐：${JSON.stringify(H.target_state_change_ids)}`);
  process.exit(2);
}
console.log(`  handoff：TARGET=${H.target}｜那两行 id=${JSON.stringify(IDS)}｜副本=${H.copy}｜宽度=${WIDTH}`);

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }
const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r264-"));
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

// 一次 evaluate 取全套（🔴 这段是注入源码：里面不许出现反引号，正则里的反斜杠一律双写）
const READ = `(() => {
  const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
  const uniq = []; const seen = new Set();
  for (const n of src) { const r = n.closest("div.rounded-lg") || n.parentElement; if (r && !seen.has(r)) { seen.add(r); uniq.push(r); } }
  const box = uniq.length ? uniq[0].closest("div.overflow-y-auto") : null;
  const frow = document.querySelector('[data-testid="memory-focus"]');
  const um = Array.from(document.querySelectorAll("details")).find(d =>
    ((d.querySelector("summary") || {}).textContent || "").trim().startsWith("研伴这轮参考了"));
  const rect = n => { const b = n.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height) }; };
  const cs = n => { const c = getComputedStyle(n); return { maxH: c.maxHeight, ov: c.overflowY, disp: c.display }; };
  const usedSel = '[data-testid^="used-memory-"]:not([data-testid^="used-memory-jump"])';
  const drawer = Array.from(document.querySelectorAll("button"))
    .find(x => ["论文·知识库", "收起面板"].includes((x.textContent || "").trim()));
  const noteBox = document.querySelector('input[placeholder=${JSON.stringify(NOTE_PH)}]');
  const chatBox = document.querySelector('input[placeholder=${JSON.stringify(CHAT_PH)}]');
  return {
    innerW: window.innerWidth, innerH: window.innerHeight,
    // 🔴 首跑更正①（run1 判 RC=2，留档 输出/_logs/r264_w_run1.log）：原来只拿 noteRect 当"整棵树画出来了"的
    //    凭据，而 noteBox 是 MemoryPanel.tsx:128 那颗笔记输入框 —— N1 时记忆 tab 还没切、子树根本没挂载，
    //    它必然是 null，于是"仪器读不到"被写成"产品没画"。聊天输入框是这一屏始终存在的，拿它做非零几何自证；
    //    noteRect 留着只作申报（它在 N3a 之后才该有值）。
    noteRect: noteBox ? rect(noteBox) : null,
    chatRect: chatBox ? rect(chatBox) : null,
    rowCount: uniq.length,
    rowIds: uniq.map(r => { const s = r.querySelector('[data-testid^="mem-source-"]');
      const tt = s ? s.getAttribute("data-testid") : "";
      return tt.indexOf("mem-source-") === 0 ? parseInt(tt.replace("mem-source-", ""), 10) : null; }),
    hasBox: !!box,
    box: box ? { ...cs(box), clientH: Math.round(box.clientHeight), scrollH: Math.round(box.scrollHeight),
                 scrollTop: Math.round(box.scrollTop), rect: rect(box) } : null,
    focusN: document.querySelectorAll('[data-testid="memory-focus"]').length,
    focusMissing: !!document.querySelector('[data-testid="memory-focus-missing"]'),
    focusRect: frow ? rect(frow) : null,
    umFound: !!um, umOpen: um ? !!um.open : null,
    usedN: document.querySelectorAll(usedSel).length,
    umJumpN: um ? um.querySelectorAll('[data-testid^="used-memory-jump-"]').length : null,
    tags: Array.from(document.querySelectorAll(usedSel))
      .map(n => { const t = (n.textContent || "").trim(); const a = t.indexOf("["), b = t.indexOf("]");
        return a >= 0 && b > a ? t.slice(a + 1, b) : null; }),
    drawerLabel: drawer ? (drawer.textContent || "").trim() : null,
    drawerVisible: drawer ? Math.round(drawer.getBoundingClientRect().height) > 0 : false
  };
})()`;

// 🔴 N0b 页面侧编译自证（轮 263 连吃三次：注释里的反引号会闭合模板串、反斜杠会被吃掉一个 ⇒ 非法正则。
//    node --check 只看节点侧，看不见这一段到页面里是什么，所以这里只编不跑地编一遍。）
try { new Function("return " + READ); note("✓ N0b 注入源码页面侧编译自证（只编不跑）"); }
catch (e) { console.log(`判读：N0b 不过：注入源码在页面侧编不过 ⇒ RC=2：${e.message}`); process.exit(2); }

async function setVp(w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(1000);
}
const clickByText = (sel, text) => `(() => { const b = Array.from(document.querySelectorAll(${JSON.stringify(sel)}))
  .find(x => (x.textContent || "").trim() === ${JSON.stringify(text)}); if (b) b.click(); return !!b; })()`;
// 🔴 tab 文案是「论文 5」这种「标签＋空格＋计数」（Companion.tsx:1056）。裸 startsWith 会先撞上
//    DOM 里更靠前的窄屏抽屉按钮「论文·知识库」(:747-748) ⇒ 翻的是 panelOpen 不是 tab（轮 263 的 Q7 就这么空过）。
const clickTab = pre => `(() => { const b = Array.from(document.querySelectorAll("button"))
  .find(x => { const t = (x.textContent || "").trim(); return t === ${JSON.stringify(pre)} || t.startsWith(${JSON.stringify(pre)} + " "); });
  if (b) b.click(); return b ? (b.textContent || "").trim() : null; })()`;

// ---- N1 视口在聊天之前就定好（本轮的全部要点）----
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
check("N1 视口真的设进去了（innerWidth 与请求一致）", g0.innerW === WIDTH, `innerW=${g0.innerW} innerH=${g0.innerH}`);
if (g0.innerW !== WIDTH) await die("视口没生效 ⇒ 这一跑量的还是默认宽度，两档对照没有意义");
check("N1 聊天输入框非零几何（整棵树真画出来了，不是隐藏子树）",
  !!g0.chatRect && g0.chatRect.h > 0, `chatRect=${JSON.stringify(g0.chatRect)} noteRect=${JSON.stringify(g0.noteRect)}`);
if (!g0.chatRect || g0.chatRect.h <= 0) await die("聊天输入框零几何 ⇒ 整棵树没画，不许出结论");
note(`  N1 申报：noteRect（MemoryPanel 的笔记框）此刻=${JSON.stringify(g0.noteRect)}（还没切记忆 tab，null 是预期，不算读数）`);
if (WIDTH === 390) {
  check("N1 窄屏前提自证：右栏默认收起 ⇒ 清单盒子零几何（抽屉没开）",
    g0.drawerLabel === "论文·知识库" && (!g0.box || g0.box.clientH === 0),
    `drawerLabel=${JSON.stringify(g0.drawerLabel)} box=${g0.box ? `clientH=${g0.box.clientH} disp=${g0.box.disp}` : "无盒子"}`);
  if (g0.box && g0.box.clientH > 0) await die("窄屏那一跑盒子竟然有几何 ⇒ 我没打在抽屉那一支上（panelOpen 默认值变了？）");
}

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
check("N2 聊天框接线（值写进去、发送按钮由 disabled 翻可用）", wired, JSON.stringify(typed));
if (!wired) await die("N2 不过：交互通道没接上");
await ev(clickByText("button", "发送"));
let done = false;
for (let i = 0; i < 45; i++) {
  await sleep(1000);
  done = await ev(`!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (done) break;
}
if (!done) await die("对话那一轮 45 秒没结束（夹具的 LLM_MOCK/检索桩没接上）");

// 记忆 tab 要在**这个视口下**点（窄屏臂：tab 栏在抽屉里，抽屉没开就点不到 ⇒ 先读一下）
let tabLabel = await ev(clickTab("记忆"));
let m1 = null;
for (let i = 0; i < 14; i++) {
  await sleep(900);
  m1 = await ev(READ);
  if (m1 && m1.rowCount > 0) break;
  if (i % 4 === 3) { tabLabel = await ev(clickTab("记忆")); note(`  诊断：第 ${i + 1} 次还没读到清单行，重问一次产品自己的 load()`); }
}
// 🔴 首跑更正②（同一 run1 里想清楚的）：原来 N3a 要求"盒子非零几何"，可窄屏臂在**补救之前**盒子就该是
//    零几何（抽屉没开、`Companion.tsx:1044` 的 hidden），这条会把被测对象的默认态判成仪器坏。
//    改成按档各判自己那一支：宽屏＝盒子有几何且 ≈0.46·视口高；窄屏＝盒子在 DOM 里但 clientH==0。
//    两档都仍要求 rowCount>0（行真在 DOM 里），拿不到 0 就说明我没打在窄屏那一支。
check("N3a 清单在这一跑真进了 DOM（rowCount>0 且盒子被读到）",
  !!m1 && m1.rowCount > 0 && !!m1.box,
  m1 ? `rowCount=${m1.rowCount} clientH=${m1.box && m1.box.clientH} tab=${JSON.stringify(tabLabel)}` : "没读到");
if (!m1 || !m1.box)
  await die("N3a 不过：清单没进 DOM（tab=" + JSON.stringify(tabLabel) + "）⇒ 落点不对");
if (WIDTH === 390) {
  check("N3a 窄屏基线：抽屉未开 ⇒ 盒子在 DOM 里但 clientH==0（这是被测默认态，不是仪器坏）",
    m1.box.clientH === 0 && m1.box.maxH !== "none",
    `clientH=${m1.box.clientH} maxHeight=${m1.box.maxH}`);
  if (m1.box.clientH !== 0) await die("N3a 不过：窄屏补救前盒子竟然有几何 ⇒ 我没打在抽屉那一支");
} else {
  check("N3a 宽屏基线：帽子在场（computed 是 px 且 clientH ≈ 0.46×视口高）",
    m1.box.maxH !== "none" && Math.abs(m1.box.clientH - VH_FRAC * HEIGHT) <= TOL,
    `maxHeight=${m1.box.maxH} clientH=${m1.box.clientH} 0.46·${HEIGHT}=${(VH_FRAC * HEIGHT).toFixed(1)}`);
}
if (m1.box.maxH === "none") await die("N3a 不过：基线那一趟帽子不在场 ⇒ 这一跑的对照没有对象");

// ---- N3 展开召回清单并点一颗目标在清单里的「看这一条」----
await ev(`(() => { const d = Array.from(document.querySelectorAll("details"))
  .find(x => ((x.querySelector("summary") || {}).textContent || "").trim().startsWith("研伴这轮参考了"));
  if (d && !d.open) d.querySelector("summary").click(); return !!d; })()`);
await sleep(700);
const opened = await ev(READ);
check("N3 展开：锁到「研伴这轮参考了」那一颗且里面有跳转按钮",
  !!opened.umFound && opened.umOpen === true && opened.umJumpN > 0,
  `umFound=${opened.umFound} umOpen=${opened.umOpen} usedN=${opened.usedN} umJumpN=${opened.umJumpN} tags=${JSON.stringify(opened.tags)}`);
if (!opened.umFound || !opened.umOpen) await die("N3 不过：那颗 details 不在或打不开");
if (!opened.umJumpN) await die("N3 不过：召回的 " + opened.usedN + " 条没有一条带 event_id（tags=" + JSON.stringify(opened.tags) +
  "）⇒ 命中态在这一跑构造不出来（这是夹具状态，不是产品红）");
const onPanel = new Set(opened.rowIds.filter(x => typeof x === "number"));
const pick = opened.tags && opened.umJumpN ? null : null;
const cand = opened.umJumpN ? null : null;
void pick; void cand;
const jumpIds = await ev(`Array.from(document.querySelectorAll('[data-testid^="used-memory-jump-"]'))
  .map(b => parseInt(b.getAttribute("data-event-id"), 10))`);
const chosen = jumpIds.find(x => onPanel.has(x));
check("N3 有一颗跳转的目标确实在屏上清单里（命中态构造得出来）", chosen !== undefined,
  `屏上行 id ${JSON.stringify([...onPanel])}｜按钮 id ${JSON.stringify(jumpIds)}`);
if (chosen === undefined) await die("N3 不过：没有一颗跳转的目标落在清单窗口内 ⇒ 命中态构造不出来，本轮没有读数");
await ev(`(() => { const b = Array.from(document.querySelectorAll('[data-testid^="used-memory-jump-"]'))
  .find(x => parseInt(x.getAttribute("data-event-id"), 10) === ${chosen}); if (b) b.click(); return !!b; })()`);
let m2 = null;
for (let i = 0; i < 12; i++) {
  await sleep(900);
  m2 = await ev(READ);
  if (m2 && m2.focusN === 1) break;
}
check("N3b 命中态构造成功：焦点行恰好 1 颗且 computed max-height 是 none",
  !!m2 && m2.focusN === 1 && !m2.focusMissing && m2.box && m2.box.maxH === "none",
  m2 ? `focusN=${m2.focusN} missing=${m2.focusMissing} maxHeight=${m2.box && m2.box.maxH} clientH=${m2.box && m2.box.clientH}` : "没读到");
if (!m2 || m2.focusN !== 1) await die("N3b 不过：跳转没落到命中态（focusN=" + (m2 && m2.focusN) + "）");
if (!m2.box || m2.box.maxH !== "none") await die("N3b 不过：命中态帽子没摘 ⇒ 归因作废（:154 三元方向读反了）");

// ---- N4 主读数：补救之前，这一行到底在不在这儿、看不看得见 ----
const visOf = m => {
  if (!m.box || m.box.clientH <= 0) return null;                       // 整棵子树没画 ⇒ 不派"看不见"
  if (!m.focusRect) return null;
  return m.focusRect.top >= 0 && m.focusRect.bottom <= m.innerH;
};
const visBefore = visOf(m2);
note(`  N4 读数（补救前）：innerH=${m2.innerH} 盒子 clientH=${m2.box.clientH} disp=${m2.box.disp} ` +
     `scrollTop=${m2.box.scrollTop}｜焦点行 rect=${JSON.stringify(m2.focusRect)}｜drawer=${JSON.stringify(m2.drawerLabel)} ` +
     `visible=${m2.drawerVisible} ⇒ 完整落在视口内=${visBefore === null ? "null（这一档不派看得见/看不见）" : visBefore}`);

// ---- N5 牙甲：补救（开抽屉）之后盒子必须从 0 变非 0；宽屏臂这一档本来就非零 ⇒ 跳过并申报 ----
let m3 = null, visAfter = null, remedied = "skipped";
mkdirSync(outdir, { recursive: true });
const shotBefore = await shootWrap("before", m2);
if (WIDTH === 390 && m2.box.clientH === 0) {
  await ev(clickByText("button", "论文·知识库"));
  await sleep(900);
  m3 = await ev(READ);
  remedied = m3 && m3.box && m3.box.clientH > 0 ? "opened-drawer" : "no-effect";
  visAfter = visOf(m3 || m2);
  check("N5 牙甲：开抽屉之后盒子 clientH 从 0 变非 0，且焦点行仍在（跳转没白点）",
    remedied === "opened-drawer" && !!m3 && m3.focusN === 1,
    `补救=${remedied} clientH ${m2.box.clientH}→${m3 && m3.box && m3.box.clientH} focusN=${m3 && m3.focusN}`);
  if (remedied !== "opened-drawer") await die("N5 牙甲没咬住：抽屉没开或开完还是零几何 ⇒ 尺子没牙");
  if (!m3 || m3.focusN !== 1) await die("N5 牙甲没咬住：开完抽屉焦点行没了 ⇒ 那颗「看这一条」其实没生效");
} else {
  note(`  N5 牙甲在这一臂**跳过**（宽屏盒子本来就非零：clientH=${m2.box.clientH}）⇒ 跳过已申报，不算通过`);
}
const shotAfter = await shootWrap("after", m3 || m2);

// ---- N7b 会话内切 tab 是不是出口（**读数的两支都不判退出码**，先量再写；放在刷新之前，
//      因为刷新会把 projectId 一起带走、面板压根不挂载，那时量不到任何东西）----
const awayTab = await ev(clickTab("论文"));
await sleep(900);
const homeTab = await ev(clickTab("记忆"));
await sleep(1400);
const m5 = await ev(READ);
check("N7b 切走再切回这一格量得到（面板回来了、清单有行）",
  !!m5 && m5.rowCount > 0 && !!m5.box,
  m5 ? `切到 ${JSON.stringify(awayTab)} 回 ${JSON.stringify(homeTab)}｜rowCount=${m5.rowCount} focusN=${m5.focusN} maxH=${m5.box && m5.box.maxH}` : "没读到");
note(`  N7b 读数（两支都算成立）：会话内切 tab 之后 focusN=${m5 && m5.focusN}、max-height=${m5 && m5.box && m5.box.maxH}`
  + `｜${m5 && m5.focusN === 1 ? "命中态**跟过去了** ⇒ 切 tab 不是出口" : "命中态**没跟过去** ⇒ 会话里存在别的出口，得回代码找那一格"}`);

// ---- N7 出口形态（🔴 首跑更正③：run2 判 RC=2，留档 输出/_logs/r264_w_run2.log）----
// 预登记的 N7 假设"刷新之后帽子回来"，实测读数是 focusN=0 **且 box=null**——那不是"回到未命中态"，
// 而是整块面板没挂载。现读机制：`Companion.tsx:1405` 渲染条件是 `tab === "memory" && projectId`，
// 而 projectId 的唯一写点是聊天响应（轮 259 T0），刷新后它就是 null ⇒ 面板压根不画。
// ⇒ focusN==0 在这个位置是**空真通过**（零几何那一族的老坑），不能当"出口"证据。
// 改成两条各自可测：N7a 刷新后面板确实没挂载（申报"刷新丢的是项目身份，不是焦点态"）；
//                N7b 会话内把 tab 切走再切回，命中态是否仍在（`setMemFocus` 只有 :872 一个写点 ⇒ 预期仍在）。
await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
await setVp(WIDTH, HEIGHT);
await sleep(1500);
const backTab = await ev(clickTab("记忆"));
if (WIDTH === 390) { await ev(clickByText("button", "论文·知识库")); await sleep(700); await ev(clickTab("记忆")); }
await sleep(1500);
const m4 = await ev(READ);
check("N7a 刷新之后：面板整块没挂载（box==null 且 rowCount==0）⇒ 刷新丢的是 projectId，不是焦点态",
  !!m4 && m4.rowCount === 0 && !m4.box,
  m4 ? `点回 ${JSON.stringify(backTab)}｜rowCount=${m4.rowCount} box=${m4.box ? "有" : "null"} focusN=${m4.focusN}` : "没读到");
if (!m4 || m4.rowCount > 0 || m4.box)
  await die("N7a 不过：刷新后面板还在 ⇒ 我对 projectId 生命周期的现读不对，得回代码重看");
note("  N7a 申报：这里 focusN==0 **不是**帽子回来的证据，是没东西可画；旧那句『唯一出口是刷新』要按此收窄");

// ---- N6 牙乙：两档必须不同形（同一份仪器在 390 与 1280 读出不一样的补救前几何）----
const toothB = { width: WIDTH, boxClientHBeforeRemedy: m2.box.clientH, drawerLabelBefore: opened.drawerLabel,
                 remedied, visBefore, visAfter };
note(`  N6 读数（跨臂对照用，另一臂的 json 在 输出/_scratch/ 下同名）：${JSON.stringify(toothB)}`);
check("N6 牙乙：这一臂的补救前几何与它自己那一支的机制同形（390 必为 0／1280 必非 0）",
  WIDTH === 390 ? m2.box.clientH === 0 : m2.box.clientH > 0,
  `宽度=${WIDTH} 补救前 clientH=${m2.box.clientH}`);

dump({ width: WIDTH, height: HEIGHT, vhFraction: VH_FRAC, handoff: H,
       mount: g0, baseline: m1, opened: { usedN: opened.usedN, umJumpN: opened.umJumpN, tags: opened.tags,
                                          drawerLabel: opened.drawerLabel, drawerVisible: opened.drawerVisible },
       jumpIds, chosen, focus: m2, visBefore, remedy: m3, visAfter, tabAwayBack: m5 && {
         awayTab, homeTab, focusN: m5.focusN, rowCount: m5.rowCount, boxMaxH: m5.box && m5.box.maxH },
       afterReload: m4, toothB,
       shots: [shotBefore, shotAfter] });
note("N9 原始读数已落 输出/_scratch/" + prefix + "_state.json");

async function shootWrap(tag, m) {
  const file = path.join(outdir, `${prefix}_${tag}_${WIDTH}.png`);
  if (existsSync(file)) await die(`图名已存在，拒绝覆盖：${file}`);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  check(`N8 图落盘：${tag}_${WIDTH}`, bytes > 0 && !!m && !!m.box,
    `${file}（${bytes} B）clientH=${m && m.box && m.box.clientH} maxH=${m && m.box && m.box.maxH}`);
  return { file, bytes };
}

edge.kill();
const hard = fails.filter(x => !x.startsWith("N8 图落盘"));
if (hard.length) {
  console.log(`判读：${hard.length} 条自证不成立 ⇒ 读数作废（RC=2）：${hard.join("；")}`);
  process.exit(2);
}
console.log(`判读：SCRATCH_RC=0 读数成立｜宽度=${WIDTH}｜补救前盒子 clientH=${m2.box.clientH}` +
  `｜补救=${remedied}｜完整落在视口内：补救前=${JSON.stringify(visBefore)} 补救后=${JSON.stringify(visAfter)}` +
  `｜刷新后帽子回来=${JSON.stringify(!!m4 && m4.box && m4.box.maxH !== "none")}`);
process.exit(0);
