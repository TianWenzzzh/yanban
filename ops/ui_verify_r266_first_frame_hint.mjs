// 轮 266 呈现面：清单**还没加载**的那一帧，屏上同时有哪几句话（未决 45 那一格）。
//
// 出处＝v25 接棒件 §2 预登记的轮 266 Step 1（S1＋S2＋S3＋S4）。为什么要这一跑：
//   轮 265 两臂读到的都是**加载完成后的稳定态**，而未决 45 记的是代码阅读推断：
//   `MemoryPanel.tsx:11` 的 `items` 初值是空数组 ⇒ `:14` 的 `focusHit` 首帧必为假 ⇒
//   `:145` 那支（`typeof focusId === "number" && !focusHit`）会先画「这条不在当前清单里…」，
//   同时 `:150` 还会画「还没有记忆。聊几句或写一条，这里就会长出来。」——两句互相矛盾。
//   本轮就是去量那一帧，或者拍到相反的结果然后**公开撤回**那句推断。
// 夹具＝`输出/scripts/ui_state_missing_server_r265.py --tag r266m|r266n --port …`（轮 265 那套，
//   副本上造「窗口已饱和」的项目，两态齐备）。🔴 延迟**全在仪器侧**：CDP `Fetch.enable` 拦
//   `*/companion/memory/*/all`，`requestPaused` 之后等 ≥1.5s 再 `continueRequest`——
//   不在产品进程里 sleep、不改 `MemoryPanel.tsx`/`Companion.tsx`/`router.py`。
//   零真检索（只桩 `engine.search_for_intent`）、零真模型调用（`LLM_MOCK=1`）、零产品代码。
//
// 预登记判据（跑之前写死；红了只能改**测量**并把理由追加在这里，判据实质不许放宽）
//   F0 不碰浏览器的自检在 spawn(EDGE) 之前：宽度只允 390／1280；handoff 在场且有 `inside_ids`
//      （本轮要点的必须是**窗口内**那颗——只有它能在放行后把提示归 0，构成正向对照）；图名不存在。
//   F0b 注入源码**页面侧编译自证**（只编不跑）。
//   F1 视口在聊天之前就定好＋非零几何自证（聊天输入框 rect 有高度）。
//   F2 聊天框接线自证（值写进去、发送按钮由 disabled 翻可用）。
//   F3 拦截生效自证（🔴 S4 的硬门）：`Fetch.requestPaused` 必须**至少命中 1 次**，且命中时刻与
//      放行时刻之差 ≥1200ms；命中 0 次 ⇒ RC=2（延迟没生效，后面一切读数作废，**不许**读成"屏上没那两句"）。
//   F4 🔴 主读数（延迟帧，不判退出码）：点「窗口内」那颗之后、放行之前，逐 ~120ms 采一帧
//      `{missingN, emptyN, rowCount, headPresent, boxClientH}`；🔴 点之前**不许**先切记忆 tab
//      （切了面板就提前挂载加载完，那一帧根本不存在——这是本轮的要点，不是技巧）。
//   F5 🔴 牙甲：必须存在至少一帧满足 `missingN>=1 且 emptyN>=1 且 rowCount==0 且 headPresent`
//      （`headPresent`＝「系统记得的 0 条」那一行在场＝面板真挂载了，防"没画出来"被读成"没这句话"）。
//   F6 🔴 牙乙（正向对照）：放行之后必须读到 `rowCount>0` 且 `missingN==0` 且 `emptyN==0`
//      （拿不到 ⇒ 要么延迟没生效、要么加载没完成 ⇒ RC=2，甲那一半同时作废）。
//   F7 出图并亲眼看：延迟帧一张（`_frame_`）＋放行后一张（`_after_`）。
//   🔴 首跑更正②（本轮第二次自错，判据实质没动、只把测量改对）：原来 `shoot("frame")` 写在采样循环**之后**，
//      而循环的 break 条件是"已放行且 rowCount>0" ⇒ 那一拍时清单早已加载完，`_frame_` 与 `_after_` 是同一个态。
//      证据＝两份 `r266m2_*.png` 的 sha256[:16] 都是 2164e2cc3dd59ad2、两份 `r266n_*.png` 都是 6d7788c60578b215
//      （四张已挪到 `输出/_scratch/` 下 `r266_void_` 前缀，不留在 docs 里冒充读数；`输出/_logs/r266_n_run1.log` 留着）。
//      改法＝这一拍移进循环，只在"两句同时在场且 rowCount==0 且尚未放行"那一帧拍 ⇒ 照片真的拍到它声称拍到的东西。
//      🔴 390 那一臂抽屉默认收起、面板在照片里不可见 ⇒ 不拍 `_frame_`（拍了必然与聊天面同图，
//      就是这次自错的同一个形状），该臂延迟帧判据取自 DOM 并在收尾里如实申报"没有窄屏首帧照片"。
//   F8 原始读数落 `输出/_scratch/<prefix>_frames.json`（含逐帧序列与拦截时刻）。
// 🔴 判线（跑前写死，两种结果都不许动产品代码）：
//    延迟帧里两句**同时在场** ⇒ 未决 45 从〔推断〕升〔实测〕，记为诚实性/呈现轴一条**未修**，
//      三条处置（加载未完成时两支都不画／只挡「还没有记忆」那一支／认它无所谓）**全部交回拍板**；
//    那一帧**没有**那两句（面板挂载了但提示没画）⇒ 公开撤回未决 45 那句推断，并把标题里的状态字一起改。
// 退出码：0 读数成立（判线两头都算成立）／2 拦截没生效、非零几何不过、两颗牙没咬住、加载没完成。
//
// ===== 轮 267 追加档 `--open-drawer`（v26 §2 预登记的 S2＋S3：补「窄屏学生实际看不看得见这一帧」那一格）=====
//   为什么加这一档：轮 266 的 390 臂抽屉默认收起 ⇒ 首帧照片拍不到面板，那一格**未量**（写进了天花板③）。
//   这一档＝同一台仪器、同一套判据，只在**尚未放行**的那一帧多点一次「论文·知识库」把抽屉开出来
//   （仪器侧一次交互，不改产品代码），然后量那两句在不在屏上、rect 是否非零，并真的拍到照片里。
//   🔴 延迟必须加长（`--delay 4000`）：开抽屉＋等重排要 ~700ms，1800ms 的窗口不够；分母仍是**注入延迟下的采样帧**。
//   G1 抽屉真开：点「论文·知识库」必须返回 true，且盒子 `boxClientH` 从 0 变非 0（拿不到＝交互没生效，不是产品没画）。
//   G2 开完抽屉两句**仍在场**且各自 rect 高度 >0（`missingRect`／新增的 `emptyRect`），且 `rowCount` 仍是 0；
//      🔴 零几何不算「看得见」（轮 264/265 各踩过一次的那一族）。
//   G3 这一拍必须仍在放行之前：`intercepts[0].releasedAt` 此刻必须还是 null（否则照片拍的又不是首帧）。
//   🔴 轮 267 首跑更正（`--open-drawer` 第一次跑 RC=2，留档 `输出/_logs/r267_n_open_run1.log`）：
//      G1 原本拿「盒子 `boxClientH` 从 0 变非 0」当「抽屉真开」的权威，而那个盒子是 `uniq[0].closest("div.overflow-y-auto")`
//      ——**清单没有行时它按构造就是 null**，而本轮量的恰恰是 `rowCount==0` 那一帧 ⇒ 判据永远取不到值。
//      红的是我的取数层级（轮 266 自错①的同一族：权威没取在真正持有它的那一层），不是产品。
//      改法＝权威换成**抽屉按钮文案翻转**（「论文·知识库」→「收起面板」，就是 `panelOpen` 的直接读数），
//      `boxClientH` 降级为申报值并写明「rows==0 时为 null」。判据实质（「抽屉真开」）一个字没放宽。
//      同一次失败读数里 G2 已给出非零 rect（miss h=36／empty h=19，视口 390x1400）——抽屉其实开了，只是我当时没拿对证据。
//   S3 两颗牙（沿用 F5/F6，互斥）：甲＝G1＋G2 成立（窄屏这一帧真看得见）；乙＝放行加载完之后两句都消失、
//      焦点行仍在（F6/F6b）——拿不到就说明是定位器被我改坏了。判线：甲成立 ⇒ 窄屏可见性从「未量」变〔实测〕；
//      甲不成立 ⇒ 分清「抽屉没开」（RC=2，尺子问题）与「开了但屏上没这两句」（读数成立，收窄轮 266 那句呈现）。
//   用法（逐字，两档）：
//     node 输出/scripts/ui_verify_r266_first_frame_hint.mjs --base http://127.0.0.1:8241 --port 9761 --prefix r266m --width 1280
//     node 输出/scripts/ui_verify_r266_first_frame_hint.mjs --base … --port … --prefix r267n --width 390 --open-drawer --delay 4000
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { createHash } from "node:crypto";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (!a.startsWith("--")) continue;
  const key = a.slice(2), next = process.argv[i + 1];
  // 🔴 轮 267 首跑更正：原来无条件 `argv[key] = process.argv[++i]`，于是布尔开关 `--open-drawer`
  //    把后面那个真参数 `--delay` 当成自己的值吃掉 ⇒ `--delay 4000` 被静默丢弃、实跑标称 1800ms
  //    （日志 `输出/_logs/r267_n_open_run2.log` 里「标称 1800ms」就是这件事的凭据）。
  //    改法：下一个 token 以 `--` 开头（或没有下一个）就当布尔 true，不吃参数。
  if (next === undefined || next.startsWith("--")) { argv[key] = true; }
  else { argv[key] = next; i++; }
}
const base = argv.base || "http://127.0.0.1:8241";
const cdpPort = argv.port || "9761";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r266m";
const WIDTH = parseInt(argv.width || "1280", 10);
const HEIGHT = 1400;
const ROOT = "E:/AIC智能体迁移包";
const HANDOFF = path.join(ROOT, `输出/_scratch/${prefix}_handoff.json`);
const TRK = path.join(ROOT, "code/yanban/data/yanban.db");
const CHAT_PH = "说说你想研究什么…";
const TOKEN = "紫色香蕉光谱";
const CHAT_TEXT = `${TOKEN}这个方向我还没看完，再帮我补几篇`;
const EMPTY_TXT = "还没有记忆";            // MemoryPanel.tsx:150 那句的开头一截
const HEAD_TXT = "系统记得的";             // MemoryPanel.tsx:140 那一行＝面板已挂载的旁证
const OPEN = "open-drawer" in argv;         // 轮 267 档：在未放行那一帧把抽屉点开（仪器侧一次交互，不改产品代码）
const DELAY_MS = parseInt(argv.delay || "1800", 10);  // 拦下来之后压多久再放行（预登记 ≥1500；开抽屉那一档用 4000）
const MIN_HOLD_MS = 1200;                  // 实测放行间隔地板（比标称留余量）

const sha16 = p => createHash("sha256").update(readFileSync(p)).digest("hex").slice(0, 16);

// ---- F0 ----
{
  const bad = [];
  if (WIDTH !== 390 && WIDTH !== 1280) bad.push(`宽度只允 390／1280，收到 ${WIDTH}`);
  if (!existsSync(HANDOFF)) bad.push(`handoff 不在盘上：${HANDOFF}（夹具服务没起或 --tag 与 --prefix 不同名）`);
  if (OPEN && WIDTH !== 390) bad.push(`--open-drawer 只配 390（宽屏抽屉不收起，那一格没意义），收到 ${WIDTH}`);
  for (const t of (OPEN ? ["frame_open", "after"] : ["frame", "after"]))
    if (existsSync(path.join(outdir, `${prefix}_${t}_${WIDTH}.png`))) bad.push(`图名已存在，会覆盖旧图：${t}_${WIDTH}.png`);
  if (bad.length) { console.log(`判读：F0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log("✓ F0 纯字符串自检 + handoff 在场 + 不覆盖旧图（在 spawn 之前）");
}
const H = JSON.parse(readFileSync(HANDOFF, "utf-8"));
const INS = (H.inside_ids || []).map(Number), OUTS = (H.outside_ids || []).map(Number);
if (!H.target || INS.length === 0 || OUTS.length === 0) {
  console.log(`判读：F0 不过 ⇒ RC=2｜handoff 里两态 id 不齐：inside=${JSON.stringify(H.inside_ids)} outside=${JSON.stringify(H.outside_ids)}`);
  process.exit(2);
}
console.log(`  handoff：TARGET=${H.target}｜窗口内 id=${JSON.stringify(INS)}｜窗口外 id=${JSON.stringify(OUTS)}｜副本=${H.copy}`);

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }
const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r266-"));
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
const events = [];
const send = (method, params = {}) => new Promise((res, rej) => {
  const mid = ++id; pending.set(mid, { res, rej }); ws.send(JSON.stringify({ id: mid, method, params }));
});
ws.onmessage = e => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) {
    const { res, rej } = pending.get(m.id); pending.delete(m.id);
    m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result);
    return;
  }
  if (m.method) events.push({ method: m.method, params: m.params, at: Date.now() });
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
const dump = o => writeFileSync(path.join(ROOT, `输出/_scratch/${prefix}_frames.json`), JSON.stringify(o, null, 2), "utf-8");
const die = async msg => {
  console.log(`判读：${msg} ⇒ RC=2（读数作废）`);
  dump({ aborted: msg, width: WIDTH, fails, handoff: H, intercepts });
  edge.kill(); process.exit(2);
};

// 一次 evaluate 取全套（🔴 注入源码：不许反引号，正则里的反斜杠一律双写；中文匹配只用 startsWith）
const READ = `(() => {
  const qa = s => Array.from(document.querySelectorAll(s));
  const src = qa('[data-testid^="mem-source-"]');
  const uniq = []; const seen = new Set();
  for (const n of src) { const r = n.closest("div.rounded-lg") || n.parentElement; if (r && !seen.has(r)) { seen.add(r); uniq.push(r); } }
  const box = uniq.length ? uniq[0].closest("div.overflow-y-auto") : null;
  const rect = n => { const b = n.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height) }; };
  const hint = qa('[data-testid="memory-focus-missing"]');
  const um = qa("details").find(d => ((d.querySelector("summary") || {}).textContent || "").trim().startsWith("研伴这轮参考了"));
  const chatBox = document.querySelector('input[placeholder=${JSON.stringify(CHAT_PH)}]');
  const spans = qa("div,span,p");
  const head = spans.find(x => (x.textContent || "").trim().startsWith(${JSON.stringify(HEAD_TXT)}));
  const empty = spans.filter(x => { const t = (x.textContent || "").trim(); return t.startsWith(${JSON.stringify(EMPTY_TXT)}) && t.length > 6 && t.length < 60; });
  return {
    t: Date.now(), innerW: window.innerWidth, innerH: window.innerHeight,
    chatRect: chatBox ? rect(chatBox) : null,
    rowCount: uniq.length,
    rowIds: uniq.map(r => { const s = r.querySelector('[data-testid^="mem-source-"]');
      const t = s ? s.getAttribute("data-testid") : "";
      return t.indexOf("mem-source-") === 0 ? parseInt(t.replace("mem-source-", ""), 10) : null; }),
    hasBox: !!box,
    boxClientH: box ? Math.round(box.clientHeight) : null,
    headPresent: !!head, headText: head ? (head.textContent || "").trim().slice(0, 30) : null,
    missingN: hint.length,
    missingText: hint.length ? (hint[0].textContent || "").trim() : null,
    missingRect: hint.length ? rect(hint[0]) : null,
    emptyN: empty.length,
    emptyText: empty.length ? (empty[0].textContent || "").trim().slice(0, 40) : null,
    emptyRect: empty.length ? rect(empty[0]) : null,
    focusN: qa('[data-testid="memory-focus"]').length,
    drawerLabel: (() => { const d = qa("button").find(x => ["论文·知识库", "收起面板"].includes((x.textContent || "").trim()));
      return d ? (d.textContent || "").trim() : null; })(),
    umFound: !!um, umOpen: um ? !!um.open : null,
    jumpIds: qa('[data-testid^="used-memory-jump-"]').map(b => parseInt(b.getAttribute("data-event-id"), 10))
  };
})()`;

try { new Function("return " + READ); note("✓ F0b 注入源码页面侧编译自证（只编不跑）"); }
catch (e) { console.log(`判读：F0b 不过：注入源码在页面侧编不过 ⇒ RC=2：${e.message}`); process.exit(2); }

async function setVp(w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(1000);
}
const clickByText = (sel, text) => `(() => { const b = Array.from(document.querySelectorAll(${JSON.stringify(sel)}))
  .find(x => (x.textContent || "").trim() === ${JSON.stringify(text)}); if (b) b.click(); return !!b; })()`;

// ---- 拦截器：命中 /memory/*/all 就压 DELAY_MS 再放行，逐次记时刻 ----
const intercepts = [];
ws.addEventListener("message", raw => {
  const m = JSON.parse(raw.data);
  if (m.method !== "Fetch.requestPaused") return;
  const p = m.params || {};
  const rid = p.requestId;
  const rec = { rid, url: p.request.url, pausedAt: Date.now(), releasedAt: null };
  intercepts.push(rec);
  setTimeout(() => {
    rec.releasedAt = Date.now();
    send("Fetch.continueRequest", { requestId: rid }).catch(() => { rec.err = "continue 失败"; });
  }, DELAY_MS);
});

// ---- F1 ----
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
check("F1 视口真的设进去了", g0.innerW === WIDTH, `innerW=${g0.innerW}`);
if (g0.innerW !== WIDTH) await die("视口没生效 ⇒ 量的还是默认宽度");
check("F1 聊天输入框非零几何（整棵树真画出来了）", !!g0.chatRect && g0.chatRect.h > 0, JSON.stringify(g0.chatRect));
if (!g0.chatRect || g0.chatRect.h <= 0) await die("聊天输入框零几何 ⇒ 整棵树没画，不许出结论");

// ---- F2 ----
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
check("F2 聊天框接线（值写进去、发送按钮由 disabled 翻可用）", wired, JSON.stringify(typed));
if (!wired) await die("F2 不过：交互通道没接上");
await ev(clickByText("button", "发送"));
let done = false;
for (let i = 0; i < 45; i++) {
  await sleep(1000);
  done = await ev(`!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (done) break;
}
if (!done) await die("对话那一轮 45 秒没结束（夹具的 LLM_MOCK/检索桩没接上）");

// 展开召回清单（在聊天列里，**不切记忆 tab**——切了面板就提前挂载加载完，那一帧根本不存在）
await ev(`(() => { const d = Array.from(document.querySelectorAll("details"))
  .find(x => ((x.querySelector("summary") || {}).textContent || "").trim().startsWith("研伴这轮参考了"));
  if (d && !d.open) d.querySelector("summary").click(); return !!d; })()`);
await sleep(700);
const pre = await ev(READ);
check("F3a 展开：锁到「研伴这轮参考了」且里面有跳转按钮", !!pre.umFound && pre.umOpen === true && pre.jumpIds.length > 0,
  `umFound=${pre.umFound} umOpen=${pre.umOpen} jumpIds=${JSON.stringify(pre.jumpIds)}`);
if (!pre.umFound || !pre.umOpen) await die("F3a 不过：那颗 details 不在或打不开");
const onPanel = new Set((pre.rowIds || []).filter(x => typeof x === "number"));
// 🔴 首跑更正（M_RC=2 那次，留档 `输出/_logs/r266_m_run1.log`）：原来拿**屏上清单行**当"窗口内"的权威，
//    而本轮按判线要求**不许先切记忆 tab** ⇒ 点之前面板根本没挂载、rowIds 恒为空，于是"一颗窗口内的按钮"
//    永远找不到。这不是判据太严，是我把权威取错了地方：窗口内/外的权威＝夹具服务现调产品路由
//    `router.list_memories` 算出来的那份（handoff 的 `inside_ids`），DOM 那份留到放行之后当**事后对账**。
const inSet = new Set(INS);
const pickIn = pre.jumpIds.find(x => typeof x === "number" && inSet.has(x));
check("F3b 有一颗跳转按钮的目标在窗口内（正向对照的对象，权威＝handoff 的 inside_ids）", pickIn !== undefined,
  `按钮 ${JSON.stringify(pre.jumpIds)}｜handoff 窗口内 ${JSON.stringify(INS)}｜窗口外 ${JSON.stringify(OUTS)}`);
if (pickIn === undefined) await die("F3b 不过：召回里没有一颗『窗口内』的 ⇒ 牙乙没对象（夹具状态问题，不是产品红）");
note(`  F3 申报：点之前 rowCount=${pre.rowCount} missingN=${pre.missingN} emptyN=${pre.emptyN} headPresent=${pre.headPresent}（记忆 tab 还没切，面板不该挂载）`);
check("F3c 点之前记忆面板确实还没挂载（rowCount==0）⇒ 这一趟量的才是首帧", pre.rowCount === 0,
  `rowCount=${pre.rowCount} headPresent=${pre.headPresent}`);
if (pre.rowCount !== 0) await die("F3c 不过：面板在点之前就已经挂载并加载完 ⇒ 首帧这一格量不到（本轮没有读数）");

// ---- 开拦截 → 点跳转 → 逐帧采（🔴 延迟帧那张照片必须在这一段里拍，见 F7 首跑更正②）----
mkdirSync(outdir, { recursive: true });
async function shoot(tag, f) {
  const file = path.join(outdir, `${prefix}_${tag}_${WIDTH}.png`);
  if (existsSync(file)) await die(`图名已存在，拒绝覆盖：${file}`);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  check(`F7 图落盘：${tag}_${WIDTH}`, bytes > 0, `${file}（${bytes} B）rows=${f && f.rowCount} miss=${f && f.missingN} empty=${f && f.emptyN}`);
  return { file, bytes };
}
await send("Fetch.enable", { patterns: [{ urlPattern: "*/companion/memory/*/all", requestStage: "Request" }] });
const clicked = await ev(`(() => { const b = Array.from(document.querySelectorAll('[data-testid^="used-memory-jump-"]'))
  .find(x => parseInt(x.getAttribute("data-event-id"), 10) === ${pickIn}); if (b) b.click(); return !!b; })()`);
if (!clicked) await die("F4 不过：那颗跳转按钮没点到 ⇒ 落点不对");
const frames = [];
const t0 = Date.now();
let released = false;
let shotFrame = null;
let openRead = null;
const wantShot = OPEN ? true : WIDTH !== 390;
while (Date.now() - t0 < 12000) {
  const f = await ev(READ);
  frames.push(f);
  if (!released && shotFrame === null && wantShot &&
      f.missingN >= 1 && f.emptyN >= 1 && f.rowCount === 0 && f.headPresent) {
    let fr = f;
    if (OPEN) {
      const clicked = await ev(clickByText("button", "论文·知识库"));
      await sleep(700);
      openRead = await ev(READ);
      check("G1 抽屉真开：按钮文案从「论文·知识库」翻到「收起面板」（＝panelOpen 的直接读数）",
        clicked === true && f.drawerLabel === "论文·知识库" && !!openRead && openRead.drawerLabel === "收起面板",
        `clicked=${clicked}｜label ${f.drawerLabel}→${openRead && openRead.drawerLabel}` +
        `｜boxClientH ${f.boxClientH}→${openRead && openRead.boxClientH}（rows==0 时那个盒子按构造不存在＝null，见头里首跑更正）`);
      check("G2 开完抽屉两句仍在场、rowCount 仍为 0，且各自 rect 高度 >0（零几何不算「看得见」）",
        !!openRead && openRead.missingN >= 1 && openRead.emptyN >= 1 && openRead.rowCount === 0 &&
        !!openRead.missingRect && openRead.missingRect.h > 0 && !!openRead.emptyRect && openRead.emptyRect.h > 0,
        openRead ? `miss=${openRead.missingN} empty=${openRead.emptyN} rows=${openRead.rowCount} ` +
          `missRect=${JSON.stringify(openRead.missingRect)} emptyRect=${JSON.stringify(openRead.emptyRect)} ` +
          `视口=${openRead.innerW}x${openRead.innerH}` : "没读到");
      check("G3 这一拍仍在放行之前（否则照片拍的又不是首帧）",
        intercepts.length > 0 && intercepts[0].releasedAt === null,
        `now=${Date.now()} releasedAt=${intercepts.length ? intercepts[0].releasedAt : null}`);
      if (clicked !== true || !openRead || openRead.drawerLabel !== "收起面板")
        await die("G1 不过：抽屉没真开（文案没翻）⇒ 窄屏可见性这一格量不到（尺子问题，不是产品红）");
      fr = openRead;
    }
    shotFrame = await shoot(OPEN ? "frame_open" : "frame", fr);
  }
  if (intercepts.length && intercepts[0].releasedAt) released = true;
  if (released && f.rowCount > 0) break;
  await sleep(120);
}
await send("Fetch.disable", {});

// ---- F3 拦截生效自证 ----
const holds = intercepts.map(i => (i.releasedAt || 0) - i.pausedAt);
const maxHold = holds.length ? Math.max(...holds) : 0;
check("F3 拦截生效：/memory/*/all 至少被拦下 1 次，且最长一次压制 ≥1200ms",
  intercepts.length >= 1 && maxHold >= MIN_HOLD_MS,
  `命中 ${intercepts.length} 次｜压制时长 ${JSON.stringify(holds)}｜标称 ${DELAY_MS}ms`);
if (intercepts.length === 0) await die("F3 不过：一次都没拦到 ⇒ 延迟没生效，后面所有读数作废（**不许**读成『屏上没那两句』）");
if (maxHold < MIN_HOLD_MS) await die(`F3 不过：最长一次只压了 ${maxHold}ms ＜${MIN_HOLD_MS}ms ⇒ 帧太短，读数不可信`);
note(`  F4 逐帧（共 ${frames.length} 帧）：` + frames.map(f =>
  `{t=${f.t - t0}ms rows=${f.rowCount} miss=${f.missingN} empty=${f.emptyN} head=${f.headPresent ? 1 : 0} focus=${f.focusN}}`).join(" "));

// ---- F5 牙甲 ----
const frameHit = frames.filter(f => f.missingN >= 1 && f.emptyN >= 1 && f.rowCount === 0 && f.headPresent);
check("F5 牙甲：延迟帧里「这条不在当前清单里」与「还没有记忆」同时在场，且面板已挂载（rowCount==0）",
  frameHit.length > 0, `命中 ${frameHit.length}/${frames.length} 帧` +
  (frameHit.length ? `｜例：missingText=${JSON.stringify(frameHit[0].missingText)} emptyText=${JSON.stringify(frameHit[0].emptyText)} head=${JSON.stringify(frameHit[0].headText)}` : ""));
// 🔴 空集单独判红那一族：一帧都没满足时，先分清是「面板没挂载」还是「挂载了但没画那两句」
const mountedFrames = frames.filter(f => f.headPresent);
note(`  F5 申报：面板已挂载（headPresent）的帧有 ${mountedFrames.length} 帧；其中 rowCount==0 的 ${
  frames.filter(f => f.headPresent && f.rowCount === 0).length} 帧；这些帧里 missingN>=1 的 ${
  frames.filter(f => f.headPresent && f.rowCount === 0 && f.missingN >= 1).length} 帧、emptyN>=1 的 ${
  frames.filter(f => f.headPresent && f.rowCount === 0 && f.emptyN >= 1).length} 帧`);

// 🔴 F7 的第二半：延迟帧那张照片必须真的在未放行时拍到。轮 267 的 `--open-drawer` 档拍的是「开完抽屉的那一帧」。
if (OPEN)
  check("F7 开抽屉后的延迟帧照片拍到", shotFrame !== null && !!openRead,
    shotFrame ? shotFrame.file : "循环里一次都没拍成");
else if (WIDTH === 390)
  note("  F7 申报：390 抽屉默认收起、面板在照片里不可见 ⇒ 不拍 `_frame_`（那一拍必然与聊天面同图）；该臂延迟帧判据取自 DOM");
else
  check("F7 延迟帧照片在放行之前拍到", shotFrame !== null, shotFrame ? shotFrame.file : "循环里一次都没拍成");

// ---- F6 牙乙：放行之后 ----
const last = frames[frames.length - 1];
check("F6 牙乙：放行并加载完之后 清单有行、缺失提示 0 颗、「还没有记忆」也 0 颗",
  !!last && last.rowCount > 0 && last.missingN === 0 && last.emptyN === 0,
  last ? `rows=${last.rowCount} miss=${last.missingN} empty=${last.emptyN} focus=${last.focusN}` : "没读到帧");
if (!last || last.rowCount === 0) await die("F6 牙乙没咬住：放行之后清单还是空的 ⇒ 加载没完成，甲那一半同时作废");
if (last.missingN !== 0 || last.emptyN !== 0)
  await die("F6 牙乙没咬住：加载完之后那两句还在 ⇒ 定位器/文案匹配被我改坏了（或提示不随状态走）");
// 事后对账（🔴 收紧不放宽）：放行之后，那颗"窗口内"的目标必须真的画成焦点行——证明 handoff 的窗口权威
//    与屏面清单同一份（若不等，说明我信错了权威，F3b 的取数要回炉）。
check("F6b 事后对账：放行后清单里确有那颗目标行，且焦点行 1 颗",
  (last.rowIds || []).includes(pickIn) && last.focusN === 1,
  `pickIn=${pickIn} 在 rowIds=${(last.rowIds || []).length} 条里＝${(last.rowIds || []).includes(pickIn)} focusN=${last.focusN}`);
if (!(last.rowIds || []).includes(pickIn))
  await die("F6b 不过：放行后清单里没有那颗『窗口内』的目标 ⇒ handoff 的窗口权威与屏面不同一份，读数作废");
const shotAfter = await shoot("after", last);

const shaNow = sha16(TRK);
check("F9 只读自证：被跟踪库 sha256[:16] 与夹具派生副本之前逐字相等", shaNow === H.tracked_sha16_before,
  `${shaNow} vs ${H.tracked_sha16_before}`);
if (shaNow !== H.tracked_sha16_before) {
  console.log("判读：F9 不过 ⇒ RC=2（读数作废：这趟碰了被跟踪库）");
  dump({ aborted: "F9", width: WIDTH, shaNow, handoff: H });
  edge.kill(); process.exit(2);
}

const verdict = frameHit.length > 0
  ? "延迟帧里两句同时在场 ⇒ 未决 45 从〔推断〕升〔实测〕，记未修并把三条处置交回拍板"
  : "延迟帧里没有那两句（面板挂载了却没画）⇒ 公开撤回未决 45 那句推断";
dump({ width: WIDTH, height: HEIGHT, delayMs: DELAY_MS, openDrawer: OPEN, handoff: H, pickIn, pre,
       intercepts, holds, maxHold, frames, frameHitCount: frameHit.length,
       mountedFrames: mountedFrames.length, openRead, after: last, verdict,
       tracked_sha16_after: shaNow, shots: [shotFrame, shotAfter].filter(Boolean) });
note(`  判线读数：${verdict}`);

edge.kill();
const hard = fails.filter(x => !x.startsWith("F7 图落盘"));
if (hard.length) {
  console.log(`判读：${hard.length} 条自证不成立 ⇒ 读数作废（RC=2）：${hard.join("；")}`);
  process.exit(2);
}
console.log(`判读：R266_RC=0 读数成立｜宽度=${WIDTH}｜拦下 ${intercepts.length} 次（最长 ${maxHold}ms）` +
  `｜延迟帧命中 ${frameHit.length}/${frames.length}｜放行后 rows=${last.rowCount} miss=${last.missingN} empty=${last.emptyN}｜${verdict}`);
process.exit(0);
