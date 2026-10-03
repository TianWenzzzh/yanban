// 轮 263 呈现面：46vh 剩下的那一支——**命中跳转（focusHit）时"不打帽"到底兑现成什么**。
//
// 出处＝v22 接棒件 §2 预登记的轮 263 Step 1。假设（跑前写死，来自现读源码）：
//   `MemoryPanel.tsx:154` 是三元 `${focusHit ? "" : "max-h-[46vh] "}space-y-1.5 overflow-y-auto`
//   ⇒ 命中（点「看这一条」，`Companion.tsx:872` 一次同时 setMemFocus＋setTab("memory")）那一趟**不打帽**，
//   由外层面板体来滚（`:50` 的 `scrollIntoView({block:"center"})`；轮 206 的改法）。
// 夹具＝`输出/scripts/ui_state_pair_server_r259.py --tag r263_focus --pair-index 0 --port ...`
//   （只桩 `prepare_context` 的 pid 一处；副本库；LLM_MOCK ⇒ 零真检索、零真模型调用、零产品代码改动）。
//
// 预登记判据（跑之前写死；红了只能改**测量**并把理由追加在这里，判据实质不许放宽）
//   Q0 不碰浏览器的自检在 spawn(EDGE) 之前（轮 246：之后 exit(2) 会撞 Windows libuv 断言变 127）；图名必须不存在。
//   Q1 面板真挂载 ＋ 🔴 **非零几何自证**（轮 262 首跑更正④的教训：零几何上"看得见"是空真的）
//      ＋ 落点自证：屏上 `mem-source-<id>` 含 handoff 那两枚行 id。
//   Q2 🔴 **未命中态基线**：`getComputedStyle(box).maxHeight` 必须是 px（不是 none）且 |clientH − 0.46·H| ≤ 1.5；
//      不成立 ⇒ 我根本没打在 `:154` 三元的那一支上，RC=2。
//   Q3 🔴 **主读数（命中态）**：展开 `<details>`（点 summary，走真交互通道）→ 挑一颗 `data-event-id`
//      **确实在屏上清单里**的 `used-memory-jump-*` 点下去 → `[data-testid="memory-focus"]` 恰好 1 颗；
//      量三件：① computed maxHeight 必须翻成 `none`；② 盒子 clientH == scrollH（自己不再滚）；
//      ③ 外层面板体（`div.min-h-0.flex-1.overflow-y-auto`）scrollH > clientH（滚的换了个人）。
//      ①不翻 ⇒ 归因错，RC=2。②③不过 ⇒ 记为"命中态仍被裁"，按判线走（不判 RC=2，那是产品结论）。
//   Q4 目标行在**未额外滚动**时是否完整落在窗口可视框内（`row.top>=0 && row.bottom<=innerHeight`）——
//      这条是**读数**，不决定退出码（命中态由 `scrollIntoView` 摆位，两种形状都合法）。
//   Q5 🔴 **牙甲（必须动）**：同一趟 未命中→命中 前后，computed maxHeight 必须从 px 翻成 none 且 clientH 必须变。
//      翻不动 ⇒ 尺子没牙，RC=2（不许拿"点了没反应"当产品结论）。
//   Q6 🔴 **牙乙（正向对照）**：命中态下把视口高从 1400 改到 900 ⇒ 盒子 clientH 两次读数必须**相等**
//      （没帽子就只剩内容高）；若 clientH 按 0.46·H 跟着动 ⇒ 帽子其实还在 ⇒ 我读错了三元方向，RC=2。
//   Q7 撤销面（读数＋一条硬事实）：切到「论文」再切回「记忆」之后，computed maxHeight 仍是 `none` 吗？
//      若仍是 ⇒ 命中态**没有可撤销的 UI 入口**（除刷新），这条单独写进落档，不当缺陷判。
//   Q7b 🔴 切走自证（首跑更正⑤补的硬事实）：点「论文」之后记忆子树必须真卸载（rowCount==0 且 focusN==0），
//      否则"切回来焦点仍在"是空过 ⇒ RC=2。
//   Q8 出图三张并**亲眼看**：未命中基线（1280）、命中态（1280）、命中态（390，先点「论文·知识库」开抽屉——
//      轮 262 实测窄屏整栏默认收起，不开抽屉量到的是一棵隐藏子树）。
//   Q9 原始读数落 `输出/_scratch/r263_focus_state.json`。
// 🔴 判线（跑前写死，两种结果都不许动 `MemoryPanel.tsx`/`Companion.tsx`）：
//    命中态确实不裁 ⇒ 未决 41 的代价必须按**两态**分别报（默认态受 46vh 裁、命中态整栏展开由外层滚），
//      处置②折叠的性价比不许再拿单一档视口说话；
//    命中态仍被裁 ⇒ 轮 206 那句"改由外层面板体来滚"要重新核，并登记为未修。
// 退出码：0 = 读数成立（②③两种形状都算成立）／2 = 夹具没接上、落点不对、非零几何不过、基线没打在正确那一支、
//        或牙甲/牙乙没咬住。
// 用法（逐字）：
//   PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_state_pair_server_r259.py --tag r263_focus --pair-index 0 --port 8217
//   node 输出/scripts/ui_verify_r263_focus_no_cap.mjs --base http://127.0.0.1:8217 --port 9691 --prefix r263_focus
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8217";
const cdpPort = argv.port || "9691";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r263_focus";
const ROOT = "E:/AIC智能体迁移包";
const HANDOFF = path.join(ROOT, `输出/_scratch/${prefix}_handoff.json`);
const NOTE_PH = "例如：我导师只认中文核心期刊";
const CHAT_PH = "说说你想研究什么…";
const CHAT_TEXT = "这个方向我还想再看一下，帮我补充几篇";
const VH_FRAC = 0.46;                    // 出处＝MemoryPanel.tsx:154（轮 262 已实测：比值恒 0.46）
const TOL = 1.5;
const H_MAIN = 1400, H_SHORT = 900;

// ---- Q0 ----
{
  const bad = [];
  if (!/[一-龥]/.test(CHAT_TEXT)) bad.push("夹具文本不含中文");
  if (!existsSync(HANDOFF)) bad.push(`handoff 不在盘上：${HANDOFF}（夹具服务没起或 --tag 与 --prefix 不同名）`);
  for (const f of [`${prefix}_nocap_1280.png`, `${prefix}_focus_1280.png`, `${prefix}_focus_390.png`])
    if (existsSync(path.join(outdir, f))) bad.push(`图名已存在，会覆盖旧图：${f}`);
  if (bad.length) { console.log(`判读：Q0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log("✓ Q0 纯字符串自检 + handoff 在场 + 不覆盖旧图（在 spawn 之前）");
}
const H = JSON.parse(readFileSync(HANDOFF, "utf-8"));
const IDS = (H.target_state_change_ids || []).map(Number);
if (IDS.length < 2 || !H.target) {
  console.log(`判读：Q0 不过 ⇒ RC=2｜handoff 里那两枚行 id 不齐：${JSON.stringify(H.target_state_change_ids)}`);
  process.exit(2);
}
console.log(`  handoff：TARGET=${H.target}（${H.target_name}）那两行 id=${JSON.stringify(IDS)}｜副本=${H.copy}`);

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }
const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r263fc-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`, `--user-data-dir=${profile}`,
  "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--window-size=1280,1400", "about:blank"], { stdio: "ignore" });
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
const dump = obj => writeFileSync(path.join(ROOT, `输出/_scratch/${prefix}_state.json`), JSON.stringify(obj, null, 2), "utf-8");
const die = async msg => {
  console.log(`判读：${msg} ⇒ RC=2（读数作废）`);
  dump({ aborted: msg, fails, handoff: H });
  edge.kill(); process.exit(2);
};
const px = s => { const mm = /(-?[\d.]+)px/.exec(s || ""); return mm ? parseFloat(mm[1]) : null; };

// 一次 evaluate 取全套：盒子（清单）＋外层面板体＋焦点行＋跳转按钮＋行 id 集
const READ = `(() => {
  const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
  const uniq = []; const seen = new Set();
  for (const n of src) { const r = n.closest("div.rounded-lg") || n.parentElement; if (r && !seen.has(r)) { seen.add(r); uniq.push(r); } }
  const box = uniq.length ? uniq[0].closest("div.overflow-y-auto") : null;
  const outer = box ? box.closest("div.min-h-0") : null;
  const frow = document.querySelector('[data-testid="memory-focus"]');
  const jumps = Array.from(document.querySelectorAll('[data-testid^="used-memory-jump-"]'))
    .map(b => ({ id: parseInt(b.getAttribute("data-event-id"), 10), h: Math.round(b.getBoundingClientRect().height) }));
  const det = document.querySelector("details");
  // 🔴 按文案锁「研伴这轮参考了」那一颗 details（:862 的 summary 开头），不拿文档里第一颗 details 当它：
  //    run5 就是吃了这个亏——open=true 却 0 颗跳转，分不清「开错那颗」与「这一跑召回没有 event_id」。
  const um = Array.from(document.querySelectorAll("details")).find(d =>
    ((d.querySelector("summary") || {}).textContent || "").trim().startsWith("研伴这轮参考了"));
  const rect = n => { const b = n.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height) }; };
  const cs = n => { const c = getComputedStyle(n); return { maxH: c.maxHeight, ov: c.overflowY, disp: c.display }; };
  return {
    innerW: window.innerWidth, innerH: window.innerHeight,
    noteInputs: document.querySelectorAll('input[placeholder=${JSON.stringify(NOTE_PH)}]').length,
    // 🔴 诊断（两次跨轮同症状：面板在、清单 0 行）：这一趟到底有没有向 /memory/<pid>/all 发过请求、耗时多少
    memFetches: performance.getEntriesByType("resource")
      .filter(e => /\\/memory\\//.test(e.name))
      .map(e => ({ tail: e.name.split("/memory/")[1] || e.name.slice(-40), ms: Math.round(e.duration) })),
    rowCount: uniq.length,
    rowIds: uniq.map(r => { const s = r.querySelector('[data-testid^="mem-source-"]');
      return /^mem-source-(\\d+)$/.test(s ? s.getAttribute("data-testid") : "") ?
        parseInt((s.getAttribute("data-testid") || "").replace("mem-source-", ""), 10) : null; }),
    hasBox: !!box,
    box: box ? { ...cs(box), clientH: Math.round(box.clientHeight), scrollH: Math.round(box.scrollHeight),
                 scrollTop: Math.round(box.scrollTop), rect: rect(box) } : null,
    outer: outer ? { ...cs(outer), clientH: Math.round(outer.clientHeight), scrollH: Math.round(outer.scrollHeight),
                     scrollTop: Math.round(outer.scrollTop), cls: (outer.className || "").toString().slice(0, 60) } : null,
    // 🔴 「到底哪一层在滚」：从盒子往上走到 html，列出所有 scrollH > clientH 的层（含 documentElement）。
    //    轮 206 那句"改由外层面板体来滚"要拿这条核——外层若不滚，说明滚的是更外面那一层。
    scrollers: (() => { const out = [];
      for (let n = box; n; n = n.parentElement) {
        if (n.scrollHeight > n.clientHeight + 1) out.push({ tag: n.tagName,
          cls: (n.className || "").toString().slice(0, 46), clientH: Math.round(n.clientHeight), scrollH: Math.round(n.scrollHeight) });
      }
      const de = document.documentElement;
      if (de.scrollHeight > de.clientHeight + 1) out.push({ tag: "documentElement", cls: "", clientH: Math.round(de.clientHeight), scrollH: Math.round(de.scrollHeight) });
      return out; })(),
    focusN: document.querySelectorAll('[data-testid="memory-focus"]').length,
    focusMissing: !!document.querySelector('[data-testid="memory-focus-missing"]'),
    focusRect: frow ? rect(frow) : null,
    detailsOpen: det ? !!det.open : null, summaryN: document.querySelectorAll("details > summary").length,
    // 🔴 诊断三件（run5 的「open=true 却按钮数=0」分不开「开错那颗」与「召回里没有 event_id」）：
    //    detN=文档里 details 总数、umOpen/usedN/umJumpN 都锁在「研伴这轮参考了」那一颗内、tags 是每条的面标签。
    detN: document.querySelectorAll("details").length,
    umFound: !!um, umOpen: um ? !!um.open : null, umSummary: um ? (um.querySelector("summary").textContent || "").trim().slice(0, 26) : null,
    usedN: document.querySelectorAll('[data-testid^="used-memory-"]:not([data-testid^="used-memory-jump"])').length,
    umJumpN: um ? um.querySelectorAll('[data-testid^="used-memory-jump-"]').length : null,
    tags: Array.from(document.querySelectorAll('[data-testid^="used-memory-"]:not([data-testid^="used-memory-jump"])'))
      .map(n => { const t = (n.textContent || "").trim(); const a = t.indexOf("["), b = t.indexOf("]");
        return a >= 0 && b > a ? t.slice(a + 1, b) : null; }),
    jumps,
    drawerBtn: (() => { const t = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").trim() === "论文·知识库");
      return t ? { inDom: true, visible: Math.round(t.getBoundingClientRect().height) > 0 } : { inDom: false, visible: false }; })()
  };
})()`;

// 🔴 Q0b 页面侧编译自证（本轮连吃三次同类：r262 的 "[\d.]" 少打一个反斜杠、注释里的反引号把模板串闭合、
//    run7 的 "\[" 被模板串吃掉一个反斜杠 ⇒ 页面收到非法正则）。node --check 只看节点侧语法，看不见这段字符串
//    到页面里是什么；这里把本文件自己的这段常量当页面侧源码**只编译不调用**（new Function 编一遍即返回，
//    从不执行它），编不过就直接 RC=2，连浏览器都不起。
try { new Function("return " + READ);
  note("✓ Q0b READ 页面侧编译自证（注入源码只编不跑）");
} catch (e) {
  console.log("判读：Q0b 不过：READ 注入源码在页面侧编不过 ⇒ RC=2：" + e.message);
  process.exit(2);
}

async function setVp(w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(1000);
}
const clickByText = (sel, text) => `(() => { const b = Array.from(document.querySelectorAll(${JSON.stringify(sel)}))
  .find(x => (x.textContent || "").trim() === ${JSON.stringify(text)}); if (b) b.click(); return !!b; })()`;

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`document.querySelectorAll('input[placeholder=${JSON.stringify(CHAT_PH)}]').length === 1`);
  if (mounted) break;
}
if (!mounted) await die("聊天页没挂载（夹具服务没起或 dist 没渲出来）");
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
await sleep(300);
const wired = !!typed && !typed.err && typed.value === CHAT_TEXT && typed.wasDisabled === true && typed.nowDisabled === false;
check("Q1 聊天框接线（值写进去、发送按钮由 disabled 翻可用）", wired, JSON.stringify(typed));
if (!wired) await die("Q1 不过：交互通道没接上");
// 🔴 首跑更正①（崩溃留档 输出/_logs/r263_focus_run1.log，RC=1 而不是优雅 RC=2）：
//   原来这里传的是 '"button"'，经 JSON.stringify 之后页面收到 "\"button\"" —— 不是合法选择器，
//   querySelectorAll 直接抛 DOMException，而 ev() 的异常没人兜 ⇒ 整台仪器崩在第一次点按钮上。
//   改的是**调用点**（选择器写 'button'），判据实质一条没动。
await ev(clickByText("button", "发送"));
let done = false;
for (let i = 0; i < 45; i++) {
  await sleep(1000);
  done = await ev(`!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (done) break;
}
if (!done) await die("对话那一轮 45 秒没结束（夹具的 LLM_MOCK/检索桩没接上）");
const clickTab = pre => `(() => { const b = Array.from(document.querySelectorAll("button"))
  .find(x => { const t = (x.textContent || "").trim(); return t === ${JSON.stringify(pre)} || t.startsWith(${JSON.stringify(pre)} + " "); });
  if (b) b.click(); return b ? (b.textContent || "").trim() : null; })()`;
// 🔴 首跑更正⑤（跑前现读 DOM 顺序发现的，不是重跑撞出来的）：run4 那句 `✓ Q7` **不作数，是空过**。
//   原来 clickTab("论文") 用裸 startsWith，而窄屏抽屉那颗按钮文案「论文·知识库」(Companion.tsx:747-748)
//   在 DOM 里比 tab 栏(:1046-1057) 靠前，find() 取第一个命中 ⇒ 点到的是抽屉开关：React onClick 照触发、
//   翻的是 panelOpen 而 tab 没切，记忆子树根本没卸载 ⇒「焦点行仍在」当然成立。
//   改的是**定位器**（tab 文案是「论文 5」这种"标签+空格+计数"，:1056），判据实质一条没动；
//   并补 Q7b 中间自证：切走那一刻记忆子树必须真的不在（rowCount==0 && focusN==0）。
await ev(clickTab("记忆"));
let first = null;
for (let i = 0; i < 14; i++) {
  await sleep(900);
  first = await ev(READ);
  // 🔴 首跑更正②（`输出/_logs/r263_focus_run1.log` 崩溃、`r263_focus_run2.log` 判红）：
  //   两次跨轮同症状（noteInputs=1 但 rowCount=0，同一份副本第二跑就好）⇒ 不再靠"重跑一次"蒙过去。
  //   这里每 4 次重点一次「记忆」tab——那是产品自己的 load() 入口（`MemoryPanel.tsx:142` 那颗刷新与
  //   tab 切换都会重新拉清单），属"再问一次被测方"，不是放宽判据；判据本身（clientH>0）一个字没动。
  if (i % 4 === 3 && first && !(first.box && first.box.clientH > 0)) {
    await ev(clickTab("记忆"));
    note(`  诊断：第 ${i + 1} 次仍零几何，重点一次「记忆」tab｜已发过的 /memory 请求 ${JSON.stringify(first.memFetches)}`);
  }
  if (first && first.noteInputs === 1 && first.hasBox && first.box.clientH > 0) break;
}
check("Q1 面板挂载 + 非零几何自证（轮 262 那条空真教训）",
  !!first && first.noteInputs === 1 && !!first.box && first.box.clientH > 0 && first.rowCount > 0,
  first ? `noteInputs=${first.noteInputs} hasBox=${first.hasBox} clientH=${first.box && first.box.clientH} rowCount=${first.rowCount} /memory 请求=${JSON.stringify(first.memFetches)}` : "没读到");
if (!first || !first.box || first.box.clientH <= 0) await die("Q1 不过：盒子零几何 ⇒ 这一趟量的是隐藏子树，不许出结论");
check("Q1 落点自证：屏上看得到那两枚库内行 id", IDS.every(x => (first.rowIds || []).includes(x)),
  `要 ${JSON.stringify(IDS)}｜屏上 ${JSON.stringify(first.rowIds)}`);
if (!IDS.every(x => (first.rowIds || []).includes(x))) await die("Q1 落点不对");

// ---- Q2 未命中态基线 ----
await setVp(1280, H_MAIN);
let m0 = await ev(READ);
const maxPx0 = px(m0.box.maxH);
const dBase = maxPx0 === null ? null : Math.abs(m0.box.clientH - VH_FRAC * H_MAIN);
check("Q2 未命中态基线：帽子在场（computed 是 px 且 clientH ≈ 0.46×视口高）",
  !!m0.box && m0.box.maxH !== "none" && dBase !== null && dBase <= TOL,
  `maxHeight=${m0.box && m0.box.maxH} clientH=${m0.box && m0.box.clientH} 0.46·H=${(VH_FRAC * H_MAIN).toFixed(1)} Δ${dBase === null ? "?" : dBase.toFixed(2)}`);
if (!m0.box || m0.box.maxH === "none" || dBase === null || dBase > TOL)
  await die("Q2 不过：没打在 :154 三元" + '"' + "打帽" + '"' + "那一支，后面的对照没有对象");
// 🔴 基线那张必须在**跳转之前**拍（首跑更正③，留档 输出/_logs/r263_focus_run4.log）：原来打算"刷新一次
//   再走第二趟"去取未命中态，但第二趟的召回清单不一定还有那颗「看这一条」⇒ 一次 RC=2 是设计错，不是产品红。
mkdirSync(outdir, { recursive: true });
const shotBase = await shoot("nocap_1280", 1280, H_MAIN, false);

// ---- Q3 展开「研伴这轮参考了」那一颗 details 并挑一颗目标在清单里的跳转 ----
const openedBtn = await ev(`(() => { const d = Array.from(document.querySelectorAll("details"))
  .find(x => ((x.querySelector("summary") || {}).textContent || "").trim().startsWith("研伴这轮参考了"));
  if (!d) return null; const s = d.querySelector("summary"); if (!d.open) s.click(); return d.open; })()`);
await sleep(700);
const opened = await ev(READ);
check("Q3 展开：锁到「研伴这轮参考了」那一颗且它是开的，里面有跳转按钮",
  !!opened.umFound && opened.umOpen === true && opened.umJumpN > 0,
  `umFound=${opened.umFound} umOpen=${opened.umOpen}（这一格读的是点完之后的 open，点前状态看两张图的对照）` +
  ` usedN=${opened.usedN} umJumpN=${opened.umJumpN} tags=${JSON.stringify(opened.tags)}` +
  ` 文档内 details=${opened.detN} 案="${opened.umSummary}"`);
if (!opened.umFound) await die("Q3 不过：屏上没有「研伴这轮参考了」那一颗 details（usedMem 为空 ⇒ 本轮没召回）");
if (!opened.umOpen) await die("Q3 不过：那一颗 details 打不开");
if (!opened.umJumpN) await die("Q3 不过：召回的 " + opened.usedN + " 条没有一条带 event_id（tags=" +
  JSON.stringify(opened.tags) + "）⇒ 命中态在这一跑构造不出来；" +
  "这不是产品红，是夹具状态与上一跑不同（副本库每起一次服务才从主库重置，连跑多轮召回会变）");
const onPanel = new Set(opened.rowIds.filter(x => typeof x === "number"));
const pick = opened.jumps.find(j => onPanel.has(j.id));
check("Q3 有一颗跳转的目标确实在屏上清单里（命中态构造得出来）", !!pick,
  `屏上行 id ${JSON.stringify([...onPanel])}｜按钮 id ${JSON.stringify(opened.jumps.map(j => j.id))}`);
if (!pick) await die("Q3 不过：usedMem 里的 event_id 一个都不在清单 40 条窗口内 ⇒ 命中态在这一跑构造不出来（这本身是一格发现，但本轮没有读数）");
await ev(`(() => { const b = Array.from(document.querySelectorAll('[data-testid^="used-memory-jump-"]'))
  .find(x => parseInt(x.getAttribute("data-event-id"), 10) === ${pick.id}); if (b) b.click(); return !!b; })()`);
let m1 = null;
for (let i = 0; i < 12; i++) {
  await sleep(900);
  m1 = await ev(READ);
  if (m1 && m1.focusN === 1) break;
}
check("Q3 命中态：焦点行 `memory-focus` 恰好 1 颗（不是 focus-missing 那一支）",
  !!m1 && m1.focusN === 1 && !m1.focusMissing, m1 ? `focusN=${m1.focusN} missing=${m1.focusMissing}` : "没读到");
if (!m1 || m1.focusN !== 1) await die("Q3 不过：跳转没落到命中态（focusN=" + (m1 && m1.focusN) + "）");
const capGone = m1.box.maxH === "none";
const selfNoScroll = Math.abs(m1.box.clientH - m1.box.scrollH) <= TOL;
const outerScrolls = !!m1.outer && m1.outer.scrollH > m1.outer.clientH + TOL;
check("Q3 命中态三件之一：computed max-height 翻成 none", capGone, `maxHeight=${m1.box.maxH}`);
if (!capGone) await die("Q3 之一不过：帽子没摘 ⇒ 我把 :154 三元方向读反了，归因作废");
note(`  Q3 命中态其余两件（读数，按判线走）：盒子自滚 clientH==scrollH ${selfNoScroll ? "成立" : "不成立"}` +
     `（clientH=${m1.box.clientH} scrollH=${m1.box.scrollH}）｜外层面板体可滚 ${outerScrolls ? "成立" : "不成立"}` +
     `（${m1.outer ? `clientH=${m1.outer.clientH} scrollH=${m1.outer.scrollH} scrollTop=${m1.outer.scrollTop}` : "没找到外层 div.min-h-0"}）`);
note(`  Q3 读数：命中态下**真正在滚的层**（从盒子往上走，含 documentElement）=${JSON.stringify(m1.scrollers)}`);
note(`  Q4 读数（不判红）：焦点行 rect=${JSON.stringify(m1.focusRect)} 视口高 ${m1.innerH} ⇒ 未额外滚动时完整可见=` +
     `${!!m1.focusRect && m1.focusRect.top >= 0 && m1.focusRect.bottom <= m1.innerH}`);

// ---- Q5 牙甲：同一趟 未命中→命中 必须翻 ----
const clientMoved = m1.box.clientH > m0.box.clientH + TOL;
check("Q5 牙甲：未命中→命中 之后 maxHeight 从 px 翻成 none 且 clientH 变大",
  capGone && clientMoved, `px ${maxPx0}→none｜clientH ${m0.box.clientH}→${m1.box.clientH}`);
if (!(capGone && clientMoved)) await die("Q5 牙甲没咬住 ⇒ 尺子没牙，读数作废");

// ---- Q6 牙乙：命中态改视口高度，clientH 必须不跟 0.46·H 动 ----
await setVp(1280, H_SHORT);
const m2 = await ev(READ);
await setVp(1280, H_MAIN);
const m3 = await ev(READ);
const sameContentH = Math.abs(m2.box.clientH - m3.box.clientH) <= TOL;
const notVhBound = Math.abs(m2.box.clientH - VH_FRAC * H_SHORT) > TOL;
check("Q6 牙乙（正向对照）：命中态下改视口高 1400↔900，clientH 两次相等且不等于 0.46·H",
  sameContentH && notVhBound && m2.box.maxH === "none",
  `clientH(900)=${m2.box.clientH} clientH(1400)=${m3.box.clientH}｜0.46·900=${(VH_FRAC * H_SHORT).toFixed(1)}｜maxH ${m2.box.maxH}/${m3.box.maxH}`);
if (!(sameContentH && notVhBound)) await die("Q6 牙乙动了 ⇒ 命中态其实还被 vh 裁着，本轮那条三元读法作废");

// ---- Q7 撤销面：切走再切回（🔴 中间自证见首跑更正⑤：切走那一刻记忆子树必须真不在）----
const awayLabel = await ev(clickTab("论文"));
await sleep(700);
const away = await ev(READ);
check("Q7b 切走自证：tab 真切换了（记忆子树已卸载 ⇒ rowCount==0 且 focusN==0）",
  !!awayLabel && awayLabel !== "论文·知识库" && away.rowCount === 0 && away.focusN === 0,
  `点到的按钮文案=${JSON.stringify(awayLabel)} rowCount=${away.rowCount} focusN=${away.focusN}`);
if (!away || away.rowCount > 0 || away.focusN > 0)
  await die("Q7b 不过：那一颗按钮没把 tab 切走 ⇒「切回来焦点仍在」无从谈起（上一跑就是这样空过的）");
const backLabel = await ev(clickTab("记忆"));
await sleep(1200);
const m4 = await ev(READ);
check("Q7 切走再切回：焦点行仍在（命中态没有可撤销的 UI 入口 ⇒ 单独写进落档）",
  !!m4 && m4.focusN === 1 && m4.box.maxH === "none",
  `点回 ${JSON.stringify(backLabel)}｜focusN=${m4 && m4.focusN} maxHeight=${m4 && m4.box && m4.box.maxH} clientH=${m4 && m4.box && m4.box.clientH}`);

// ---- Q8 出图（基线那张已在 Q2 之后拍掉；这里只拍命中态两档）----
async function shoot(name, w, h, needDrawer) {
  await setVp(w, h);
  if (needDrawer) {
    // 🔴 现读 Companion.tsx:748：那颗按钮文案随 panelOpen 变（false⇒「论文·知识库」，true⇒「收起面板」），
    //    所以按文案无脑点一次会**在已经开着的时候把它关掉**（run4 的 panelOpen 正是被旧的 clickTab 误点翻开的）。
    //    改成先读当前文案再决定点不点：只有真收着才点。
    const lbl = await ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
      .find(x => ["论文·知识库", "收起面板"].includes((x.textContent || "").trim()));
      return b ? (b.textContent || "").trim() : null; })()`);
    if (lbl === null) await die(`Q8 不过：${name} 那一档找不到窄屏抽屉按钮（:747-748 那颗）`);
    if (lbl === "论文·知识库") {
      await ev(clickByText("button", "论文·知识库"));
      await sleep(900);
      note(`  Q8 ${name}：抽屉由收着被点开（按钮原案「${lbl}」）`);
    } else note(`  Q8 ${name}：抽屉本来就是开的（按钮案「${lbl}」），不再点第二下`);
  }
  const chk = await ev(READ);
  if (!chk.box || chk.box.clientH <= 0) await die(`Q8 不过：${name} 那一档零几何（抽屉没开或窄屏不出这一栏）`);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  const file = path.join(outdir, `${prefix}_${name}.png`);
  if (existsSync(file)) await die(`图名已存在，拒绝覆盖：${file}`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  check(`Q8 图落盘且出图那一趟非零几何：${name}`, bytes > 0, `${file}（${bytes} B）clientH=${chk.box.clientH} maxH=${chk.box.maxH}`);
  return { file, bytes };
}
// 命中态两张：此刻仍在命中态（Q7 已验"切走再切回焦点行仍在"），不再重走第二趟
await setVp(1280, H_MAIN);
const shotFocus1280 = await shoot("focus_1280", 1280, H_MAIN, false);
const shotFocus390 = await shoot("focus_390", 390, H_MAIN, true);
const fin = await ev(READ);

dump({ handoff: H, vhFraction: VH_FRAC, baseline: { vpH: H_MAIN, box: m0.box, maxPx0, dBase },
       focus: { pickedEventId: pick.id, box: m1.box, outer: m1.outer, scrollers: m1.scrollers,
                focusRect: m1.focusRect, capGone, selfNoScroll, outerScrolls },
       toothA: { from: m0.box.maxH, to: m1.box.maxH, clientH: [m0.box.clientH, m1.box.clientH] },
       toothB: { short: { vpH: H_SHORT, clientH: m2.box.clientH, maxH: m2.box.maxH },
                 main: { vpH: H_MAIN, clientH: m3.box.clientH, maxH: m3.box.maxH }, sameContentH, notVhBound },
       tabAwayBack: { clickedAway: awayLabel, awayRowCount: away.rowCount, awayFocusN: away.focusN,
                      clickedBack: backLabel, focusN: m4.focusN, maxH: m4.box.maxH, clientH: m4.box.clientH },
       shots: [shotBase, shotFocus1280, shotFocus390], final: fin });
note("Q9 原始读数已落 输出/_scratch/" + prefix + "_state.json");

edge.kill();
const hard = fails.filter(x => !x.startsWith("Q8 图落盘"));
if (hard.length) {
  console.log(`判读：${hard.length} 条自证不成立 ⇒ 读数作废（RC=2）：${hard.join("；")}`);
  process.exit(2);
}
console.log(`判读：FOCUS_RC=0 读数成立｜命中态帽子摘掉＝${capGone}（${maxPx0}px→none）` +
  `｜盒子自己不再滚 clientH==scrollH ${selfNoScroll ? "成立" : "不成立"}（${m1.box.clientH}/${m1.box.scrollH}）` +
  `｜外层面板体可滚 ${outerScrolls ? "成立" : "不成立"}（${m1.outer ? m1.outer.clientH + "/" + m1.outer.scrollH : "无外层"}）` +
  `｜焦点行未滚动时完整可见=${!!m1.focusRect && m1.focusRect.top >= 0 && m1.focusRect.bottom <= m1.innerH}`);
process.exit(0);
