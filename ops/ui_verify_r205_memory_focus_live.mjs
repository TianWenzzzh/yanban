// 轮 205：记忆跳转「看这一条」在**线上那台浏览器**里真点一次（关未决 4 的最后一格）。
//
// 为什么要单独一台仪器：轮 193 那 13 条判据跑在**桩掉检索与 LLM 的本地夹具**上（F1a 甚至要求
// 桩检索恰好入库三篇）。未决第 4 条末尾登记的空格就是这句：「部署过 ≠ 在那台机器上点过」——
// 「线上点了会高亮同一行」到今天仍是〔推断〕。这台仪器不打夹具，直接打公网部署。
//
// 定位器不重新猜：勾控件、composer、发送按钮三处沿用轮 203 那台**已在线上跑绿**的仪器
// （`ui_verify_r203_basis_live.mjs`）里验过的形状——`[data-testid^="step-decline-"]` 那颗 label
// 里的 input、按占位符「研究什么」定位、以及文字等于「发送」的按钮。记忆那一行的 input/按钮
// 形状取自 `webui/src/pages/MemoryPanel.tsx:128/132`（占位符「例如：我导师只认中文核心期刊」、
// 按钮「记住」），且必须先点右栏那颗「记忆…」tab 面板才渲染。
//
// 成本与配额（跑前写死）：**两轮对话、0 次检索**（两轮都勾着「本轮不检索」发，L2b 读浏览器真发出的
// 请求体证明），因此 §5「真检索长跑前先过 probe_provider_supply.py」不适用——它不打检索源。
// 记忆那一行是通过**产品自己的面板**写进去的（POST /memory/<pid>/note，不是往库里塞）。
//
// 🔴 首跑（输出/_logs/r205_live_memory_focus.log）红在写侧，红因是仪器自己的假设：我按"面板先写好
//    记忆、再发一轮"排步骤，但 `projectId` 初值是 null、只在收到 chat 响应里的 project_id 才落
//    （`webui/src/pages/Companion.tsx:123` 与 `:377`）⇒ 新 profile 第一次进页面**根本没有项目**，
//    记忆页只画那句空态「聊几句之后，这里会列出研伴记得关于你的每件事」（图 tmp_r205_live/
//    r205live_write_fail_1280.png，亲眼看过），面板不挂载 ⇒ 没有那颗输入框，而 /memory/<pid>/all
//    一次都没发过（pid=—）。所以顺序必须是：先发一轮让项目出生 → 再写记忆 → 再发一轮让它被召回。
//    这一改动只挪仪器步骤与成本口径（1 轮 → 2 轮），判据一条没放宽。
//
// 判据（跑前写死；跑红只改代码或换假设，不许回头放宽判据）：
//  L0 挂载：公网 companion 页起来，composer 上方那颗可勾控件在场、点得动（checked 能置真），
//     且它的 id ∈ 产品自报的 `GET /companion/chat/steps` 的 declinable 集。
//  L1a 项目出生：勾掉检索发第一轮，请求体带 no_search=true，气泡回来，且点「记忆…」tab 之后
//     浏览器真发过 /companion/memory/<pid>/all（pid 从那条请求里读，不由我猜）。够不到 pid ⇒ RC=2。
//  L1b 写侧：用面板输入框 + 「记住」按钮写一条 → 后端 GET /companion/memory/<pid>/all 里出现这一行
//     （id 整数、tag 非空、文本逐字等于我写进去的那句）。不成立⇒RC=2（没有可跳的目标）。
//  L2 第二轮：仍勾着检索发第二轮 ⇒ postData 再带一次 no_search=true；等到那颗 assistant 气泡写完
//     （连续两次一字不差，"还没写完"不能读成"没有角标"）。
//  L3 召回清单里 ≥1 颗「看这一条」：画面上可见、带 data-event-id，且该 id 在 L1b 那份后端清单里。
//     取不到⇒RC=2（线上这一轮没召回任何一行，属够不着，不判产品）。
//  L4 起点：点之前 active tab 不是「记忆…」、面板零行、零高亮（否则"跳过去了"没有起点）。
//  L5 点下去：active 变「记忆…」，[data-testid=memory-focus] 恰好 1 个。
//  L5b 三个来源同一条：屏上高亮行 id == 按钮 data-event-id == 后端 GET 里的那一行。
//  L6 画面上真看得见：offsetParent 非空 + boxShadow != none + 矩形落在视口内。
//  L7 1280 档：该行可见、横向溢出 0 → 图 r205live_focus_1280.png。
//  L8 390 档：重设视口后该行仍可见、溢出 0 → 图 r205live_focus_390.png；两图字节不同。
//  L9 同屏诚实性：这一轮正文气泡里没有悬空角标（[n]/【n】/#paper-* 死锚点全 0）。
//     前提不是我自己猜"这轮没论文"：L2b 已证明这一轮请求体 no_search=true ⇒ 任何数字角标都指向不存在的东西。
//
// 用法：node 输出/scripts/ui_verify_r205_memory_focus_live.mjs --base http://47.114.38.125:8041 \
//          --port 9476 --outdir tmp_r205_live --prefix r205live
// 退出码：0 全绿｜2 连不上/没挂载/够不到后端清单或召回行｜3 有判据不成立
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = (argv.base || "").replace(/\/$/, "");
const cdpPort = argv.port;
const outdir = argv.outdir || "tmp_r205_live";
const prefix = argv.prefix || "r205live";
if (!base || !cdpPort) { console.log("判读：必须给 --base 与 --port ⇒ RC=2"); process.exit(2); }
mkdirSync(outdir, { recursive: true });
const MEM_TEXT = "我导师只认中文核心期刊，其它先不看。";
const TURN1_TEXT = "我们实验室在做光伏功率预测，我想找一个还没人做的点。";
const TURN2_TEXT = "按我导师的要求，我下一步该先看哪一类文献？";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r205focus-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1600", "about:blank"], { stdio: "ignore" });

let version = null;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); break; }
  catch { await sleep(500); }
}
if (!version) { console.log(`判读：连不上 CDP :${cdpPort} ⇒ RC=2`); edge.kill(); process.exit(2); }
const page = (await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json()).find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0; const pending = new Map(); const posts = [];
ws.onmessage = e => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) {
    const { res, rej } = pending.get(m.id); pending.delete(m.id);
    m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result);
    return;
  }
  if (m.method === "Network.requestWillBeSent") {
    const r = m.params && m.params.request;
    if (r && r.method === "POST") posts.push({ url: String(r.url || ""), body: String(r.postData || "") });
  }
};
await new Promise(r => ws.onopen = r);
const send = (method, params = {}) => new Promise((res, rej) => {
  const mid = ++id; pending.set(mid, { res, rej });
  ws.send(JSON.stringify({ id: mid, method, params }));
});
const ev = async expr => {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 300));
  return r.result.value;
};

const fails = []; const notes = [];
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "✓" : "🔴"} ${name}${detail ? `｜${detail}` : ""}`);
  if (!ok) fails.push(name);
};
async function shoot(name, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(1200);
  const overflow = await ev(`(() => { const d = document.documentElement; return Math.max(0, d.scrollWidth - d.clientWidth); })()`);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  const file = path.join(outdir, `${prefix}_${name}_${w}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  return { file, bytes: statSync(file).size, overflow };
}

// 一次读取把这一轮要判的东西全拿回来（同一时刻的快照，不让各判据各读各的）
const READ = `(() => {
  const jumpers = Array.from(document.querySelectorAll('[data-testid^="used-memory-jump-"]')).map(b => ({
    testid: b.getAttribute("data-testid"), eid: b.getAttribute("data-event-id"),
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
    fx = { visible: focus.offsetParent !== null, shadow: cs.boxShadow.slice(0, 44),
      top: Math.round(r.top), bottom: Math.round(r.bottom), vh: window.innerHeight };
    const src = focus.querySelector('[data-testid^="mem-source-"]');
    const mm = src ? /mem-source-(\\d+)$/.exec(src.getAttribute("data-testid")) : null;
    fx.rowId = mm ? Number(mm[1]) : null;
    fx.text = (focus.innerText || "").replace(/\\s+/g, " ").slice(0, 90);
    // 轮 206 加的机制读数：命中那一行往上找第一个会滚的祖先（清单盒子），量它自己有多少可滚内容。
    // 修之前这盒子带 46vh 的限高 + overflow-y-auto（自己滚 ⇒ scrollHeight-clientHeight>0），而它本身
    // 在窄屏里有一半在视口外 ⇒ scrollIntoView 只把行摆进盒子中间，行仍然看不见；修之后命中这一趟
    // 不打限高 ⇒ 该由外层面板体来滚（这个盒子 overflowPx≈0，且卡片整块落在视口内）。
    // 为什么量机制而不是只量「看得见吗」：线上召回哪几行不可控，命中行恰好排第 2 时改前改后
    // 都「看得见」＝这把尺子没有分辨力（轮 205 的 390 档就是这么恰好通过的）。
    let n = focus.parentElement;
    while (n && n !== document.body) {
      const s = getComputedStyle(n);
      if (/auto|scroll/.test(s.overflowY)) break;
      n = n.parentElement;
    }
    if (n && n !== document.body) {
      fx.box = { cls: String(n.className || "").slice(0, 46),
        overflowPx: n.scrollHeight - n.clientHeight, scrollTop: Math.round(n.scrollTop),
        rows: n.querySelectorAll('[data-testid^="mem-source-"]').length };
    }
  }
  const tab = Array.from(document.querySelectorAll("button"))
    .find(x => /^(论文|知识库|记忆|导图)/.test((x.textContent || "").trim()) && /bg-primary-600/.test(x.className));
  const rowsL = document.querySelectorAll('[role=log] .justify-start');
  const bub = rowsL[rowsL.length - 1];
  const bt = bub ? (bub.innerText || "").replace(/\\s+/g, " ").trim() : "";
  return { jumpers, rows, fx,
    active: tab ? (tab.textContent || "").replace(/\\s+/g, " ").trim() : null,
    summary: !!Array.from(document.querySelectorAll("summary")).find(s => /参考了/.test(s.textContent || "")),
    memTab: !!Array.from(document.querySelectorAll("button")).find(x => /^记忆/.test((x.textContent || "").trim()) && x.offsetParent !== null),
    bubbleCount: rowsL.length, bubbleLen: bt.length, bubble: bt.slice(0, 260),
    ascii: (bt.match(/\\[\\d{1,2}\\]/g) || []).length, full: (bt.match(/【\\d{1,2}】/g) || []).length,
    dead: bub ? bub.querySelectorAll('a[href^="#paper-"]').length : 0,
    overflowX: document.documentElement.scrollWidth - window.innerWidth }; })()`;

const clickWhere = pred => ev(`(() => { const el = Array.from(document.querySelectorAll("button,summary"))
  .find(${pred}); if (!el) return 0; el.click(); return 1; })()`);

await send("Network.enable");
await send("Page.navigate", { url: `${base}/?page=companion` });
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：公网页没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }
await sleep(2500);

// ── L0 挂载 + 可勾控件（形状沿用轮 203 那台已跑绿的仪器）─────────────────
// 🔴 公网那侧的 GET 会偶发 `fetch failed`（v2 跑就撞上过一次，同一支调用在 v1 拿到过
//    declinable=["search"]）。一次网络抖动不该染红一条产品判据 ⇒ 重试三次；
//    三次都够不到就按「仪器够不着」退 RC=2，不写进 fails 里冒充产品红。
async function getJson(url, tries = 3) {
  let last = null;
  for (let i = 0; i < tries; i++) {
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(20000) });
      if (!r.ok) { last = new Error(`HTTP ${r.status}`); continue; }
      return { json: await r.json(), err: null, tries: i + 1 };
    } catch (e) { last = e; await sleep(1500); }
  }
  return { json: null, err: last ? String(last.message || last) : "?", tries };
}
const stepsR = await getJson(`${base}/companion/chat/steps`);
const steps = stepsR.json;
if (!steps) console.log(`  注意：GET /companion/chat/steps 重试 ${stepsR.tries} 次仍没拿到（${stepsR.err}）`);
const d0 = await ev(`(() => { const lab = document.querySelector('[data-testid^="step-decline-"]');
  if (!lab) return null; const input = lab.querySelector("input");
  return { testid: lab.getAttribute("data-testid"),
    id: (lab.getAttribute("data-testid") || "").replace("step-decline-", ""),
    text: (lab.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 40),
    hasInput: !!input, checked: input ? !!input.checked : null }; })()`);
const clickedDecline = await ev(`(() => { const lab = document.querySelector('[data-testid^="step-decline-"]');
  if (!lab) return false; const input = lab.querySelector("input"); (input || lab).click(); return true; })()`);
const d1 = await ev(`(() => { const lab = document.querySelector('[data-testid^="step-decline-"]');
  const input = lab ? lab.querySelector("input") : null; return input ? !!input.checked : null; })()`);
if (!steps) {
  console.log(`判读：够不到 GET /companion/chat/steps（重试 ${stepsR.tries} 次：${stepsR.err}）⇒ RC=2，不判产品`);
  edge.kill(); ws.close(); process.exit(2);
}
check("L0 那颗可勾控件在场、点得动（checked=true），且 id 在产品自报的 declinable 集里",
  !!d0 && d0.hasInput && clickedDecline === true && d1 === true &&
  Array.isArray(steps.declinable) && steps.declinable.includes(d0.id),
  `控件=${d0 ? d0.testid + "/" + d0.text : "无"} checked=${d1} declinable=${JSON.stringify(steps.declinable)}`);
if (!d0 || d1 !== true) { console.log("判读：勾不上检索 ⇒ 后面全是假绿，停（RC=2）"); edge.kill(); ws.close(); process.exit(2); }

// ── 发一轮（两轮都勾着「本轮不检索」）：返回这一轮真发出的请求体 ─────────
// 🔴 v2 的 L2a/L2b 红在这里，红因是仪器：那颗按钮在 `busy` 期间被换成「停止」
//    （`webui/src/pages/Companion.tsx:1028-1038`），而我只等"气泡文字连续两次相同"就动手，
//    文字早于流闭合稳定 ⇒ 找不到「发送」=no-send、第二轮根本没发出去（它后面那条 L9 也因此
//    把自己的前提读成 undefined）。现在：发之前先等「发送」这颗回来（等到就是没在忙）。
const sendable = () => ev(`(() => { const bs = Array.from(document.querySelectorAll("button"))
    .map(b => (b.textContent || "").replace(/\\s+/g, " ").trim());
  const has = t => bs.includes(t);
  return { ready: has("发送"), busy: has("停止"),
    label: has("发送") ? "发送" : (has("停止") ? "停止" : (bs.find(t => /发送|停止|中止/.test(t)) || "none")) }; })()`);
async function waitSendable(ms = 90000) {
  const until = Date.now() + ms;
  for (;;) {
    const s = await sendable();
    if (s.ready || Date.now() > until) return s;
    await sleep(2000);
  }
}
async function sendTurn(text) {
  const before = posts.length;
  const pre = await waitSendable();
  const typed = await ev(`(() => { const all = Array.from(document.querySelectorAll("input, textarea"));
    const ta = all.find(x => (x.placeholder || "").includes("研究什么")); if (!ta) return "NOT-FOUND";
    const proto = ta.tagName === "TEXTAREA" ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(ta, ${JSON.stringify(text)});
    ta.dispatchEvent(new Event("input", { bubbles: true })); return ta.placeholder; })()`);
  await sleep(600);
  const sendRes = await ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
    .find(x => (x.textContent || "").trim() === "发送"); if (!b) return "no-send";
    if (b.disabled) return "send-disabled"; b.click(); return "clicked"; })()`);
  let sent = null;
  for (let i = 0; i < 30; i++) {
    await sleep(700);
    sent = posts.slice(before).find(p => /\/companion\/chat\/stream/.test(p.url));
    if (sent) break;
  }
  let body = {};
  try { body = JSON.parse(sent ? sent.body : "{}"); } catch { /* 判据会红，detail 给原文 */ }
  // 等那颗气泡写完（文字稳定），再等「发送」回来（流闭合）——两件事都做完才算这一轮结束
  let st = null, prev = "";
  for (let i = 0; i < 50; i++) {
    await sleep(3000);
    st = await ev(READ);
    if (st.bubbleLen > 40 && st.bubble === prev) break;
    prev = st.bubble;
  }
  const post = await waitSendable();
  return { typed, sendRes, sent, body, pre, post,
    nReq: posts.slice(before).filter(p => /\/companion\/chat\/stream/.test(p.url)).length, st };
}

const readPid = () => ev(`(() => { const e = performance.getEntriesByType("resource").map(x => x.name)
    .filter(n => /\\/companion\\/memory\\/[^/]+\\/all/.test(n));
  const m = e.length ? /\\/companion\\/memory\\/([^/]+)\\/all/.exec(e[0]) : null;
  return { pid: m ? decodeURIComponent(m[1]) : "", asked: e.length }; })()`);
const openMemTab = async () => {
  const hit = await clickWhere(`x => /^记忆/.test((x.textContent || "").trim()) && x.offsetParent !== null`);
  await sleep(1600);
  return hit;
};

// ── L1a 第一轮：项目在这一轮才出生（projectId 由 chat 响应给，见文件头）────
const t1 = await sendTurn(TURN1_TEXT);
check("L1a 第一轮真发出去且带 no_search=true；回来后气泡非空",
  t1.typed !== "NOT-FOUND" && t1.sendRes === "clicked" && t1.nReq === 1 &&
  t1.body.no_search === true && !!t1.st && t1.st.bubbleLen > 40,
  `占位符=${JSON.stringify(t1.typed)} 发送=${t1.sendRes} 请求数=${t1.nReq} no_search=${JSON.stringify(t1.body.no_search)} 正文长度=${t1.st && t1.st.bubbleLen}`);
const tab1 = await openMemTab();
let pidInfo = await readPid();
if (!pidInfo.pid) {
  const diag = await ev(`(() => { const ins = Array.from(document.querySelectorAll("input"))
      .filter(x => x.offsetParent !== null).map(x => (x.placeholder || x.type || x.tagName).slice(0, 24));
    const p = document.querySelector('[data-testid="memory-panel"]');
    return { inputs: ins, panelText: (p ? p.innerText : document.body.innerText).replace(/\\s+/g, " ").slice(0, 160) }; })()`);
  console.log(`判读：第一轮之后仍没发出过 /memory/<pid>/all（tab 点击=${tab1}）⇒ RC=2，不判产品｜诊断=${JSON.stringify(diag)}`);
  const s = await shoot("nopid", 1280, 1600);
  console.log(`  诊断图：${s.file}`);
  edge.kill(); ws.close(); process.exit(2);
}

// ── L1b 写侧：用面板那颗输入框 + 「记住」按钮写一条，再向后端要清单对账 ────
const wrote = await ev(`(() => { const ins = Array.from(document.querySelectorAll("input"))
    .find(x => x.offsetParent !== null && /只认中文核心期刊|要记住|说一句/.test(x.placeholder || ""));
  if (!ins) return "NO-INPUT";
  const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
  d.set.call(ins, ${JSON.stringify(MEM_TEXT)}); ins.dispatchEvent(new Event("input", { bubbles: true }));
  return "OK:" + ins.placeholder; })()`);
await sleep(500);
const saved = await clickWhere(`x => (x.textContent || "").trim() === "记住" && x.offsetParent !== null`);
await sleep(2200);
const be = [];
let beErr = "";
const allR = await getJson(`${base}/companion/memory/${pidInfo.pid}/all`);
if (allR.json) { for (const m of (allR.json.memories || [])) be.push({ id: m.id, kind: m.kind, tag: m.tag, text: m.text }); }
else beErr = `够不到后端清单（重试 ${allR.tries} 次：${allR.err}）`;
const mine = be.find(b => String(b.text || "").trim() === MEM_TEXT.trim());
check("L1b 面板写进去的那条记忆在后端清单里（id 整数、tag 非空、文本逐字相同）",
  tab1 === 1 && String(wrote).startsWith("OK") && saved === 1 && !!mine &&
  Number.isInteger(mine.id) && !!mine.tag,
  `tab=${tab1} 填=${JSON.stringify(wrote)} 点记住=${saved}｜pid=${pidInfo.pid} 后端 ${be.length} 行 ${beErr}｜我这行=${JSON.stringify(mine || null).slice(0, 160)}`);
if (!mine) {
  console.log("判读：写侧就没成（没有可跳的目标）⇒ RC=2，不判产品");
  const s = await shoot("write_fail", 1280, 1600);
  console.log(`  诊断图：${s.file}`);
  edge.kill(); ws.close(); process.exit(2);
}

// ── L2 第二轮：仍勾着检索发，让那一行被召回 ─────────────────────────────
const t2 = await sendTurn(TURN2_TEXT);
check("L2a 第二轮真发出去了（1 次 POST /chat/stream）且气泡写完",
  t2.typed !== "NOT-FOUND" && t2.sendRes === "clicked" && t2.nReq === 1 && !!t2.st && t2.st.bubbleLen > 40,
  `发送=${t2.sendRes} 请求数=${t2.nReq} 正文长度=${t2.st && t2.st.bubbleLen} 气泡数=${t2.st && t2.st.bubbleCount}｜按钮就绪：点前=${JSON.stringify(t2.pre)} 点后=${JSON.stringify(t2.post)}`);
check("L2b 两轮请求体都真带 no_search=true ⇒ 零检索是构造出来的（读 Network postData，不读 DOM）",
  t1.body.no_search === true && t2.body.no_search === true,
  `第一轮=${JSON.stringify(t1.body.no_search)} 第二轮=${JSON.stringify(t2.body.no_search)} 请求体=${(t2.sent ? t2.sent.body : "").slice(0, 140)}`);
check("L2c 这一轮回来了正文（气泡非空）", !!t2.st && t2.st.bubbleLen > 40,
  `长度=${t2.st ? t2.st.bubbleLen : 0} 正文=${JSON.stringify(t2.st ? t2.st.bubble : "").slice(0, 120)}`);

// ── L4 起点：先把面板切到论文页（点之前必须不在记忆页、零行、零高亮）────────
const papersTab = await clickWhere(`x => /^论文/.test((x.textContent || "").trim()) && !/bg-primary-600/.test(x.className) && x.offsetParent !== null`);
await sleep(1000);
const before = await ev(READ);
check("L4 点之前的起点：active 不是「记忆…」、面板零行、无高亮",
  papersTab === 1 && !/^记忆/.test(before.active || "") && before.rows.length === 0 && !before.fx,
  `切走论文页=${papersTab} active="${before.active}" 行=${before.rows.length} 高亮=${before.fx ? "有" : "无"}`);

// ── L3 召回清单里那颗「看这一条」（<details> 默认收起：DOM 读得到不等于看得见）──
const sumHit = await clickWhere(`x => x.tagName === "SUMMARY" && /参考了/.test(x.textContent || "")`);
await sleep(900);
const opened = await ev(READ);
const cands = opened.jumpers.filter(j => j.visible && j.eid && /^\d+$/.test(j.eid));
check("L3 召回清单里有「看这一条」：画面上可见、带 data-event-id、且 id 在后端清单里",
  opened.summary && sumHit === 1 && cands.length >= 1 && cands.every(j => be.some(b => b.id === Number(j.eid))),
  `summary 在场=${opened.summary} 点了=${sumHit} 按钮=${opened.jumpers.length} 可见带 id=${cands.length} ids=${JSON.stringify(opened.jumpers.map(j => j.eid))} 后端 ids=${JSON.stringify(be.map(b => b.id))}`);
if (!cands.length) {
  console.log(`判读：线上这一轮没召回任何一行（够不着，不判产品）⇒ RC=2`);
  const s = await shoot("nojump", 1280, 1600);
  console.log(`  诊断图：${s.file}`);
  edge.kill(); ws.close(); process.exit(2);
}

const target = cands.find(j => Number(j.eid) === mine.id) || cands[0];
if (Number(target.eid) !== mine.id) {
  notes.push(`跳的那颗是召回里的 id=${target.eid}，我这轮写进去的那行是 id=${mine.id}（召回集由后端选，不是这颗按钮能决定的）` +
    `⇒ 「写一条 → 它被召回 → 跳到它」没在同一行上闭合，闭合的是「召回一行 → 跳到面板里的同一行」`);
}
const jumped = await ev(`(() => { const b = document.querySelector('[data-testid="${target.testid}"]');
  if (!b) return 0; b.click(); return 1; })()`);
let a = null;
for (let i = 0; i < 14; i++) {
  await sleep(800);
  a = await ev(READ);
  if (a.fx) break;
}
check(`L5 点下去（点了那颗按钮=${jumped}）：active 变「记忆…」，高亮行恰好 1 个`,
  /^记忆/.test(a.active || "") && a.rows.filter(r => r.hasFocus).length === 1 && !!a.fx,
  `active="${a.active}" 行=${a.rows.length} 高亮=${a.rows.filter(r => r.hasFocus).length}`);
check("L5b 三个来源同一条：屏上高亮行 id == 按钮 data-event-id == 后端那一行（== 我写的那行=${mine.id}）",
  !!a.fx && a.fx.rowId === Number(target.eid) && be.some(b => b.id === Number(target.eid)),
  `屏上行=${a.fx && a.fx.rowId} 按钮=${target.eid} 后端有=${be.some(b => b.id === Number(target.eid))}`);
check("L6 高亮行画在屏幕上（offsetParent 非空、boxShadow 非 none、矩形在视口内）",
  !!a.fx && a.fx.visible === true && a.fx.shadow && a.fx.shadow !== "none" && a.fx.top >= 0 && a.fx.bottom <= a.fx.vh + 4,
  `visible=${a.fx && a.fx.visible} shadow="${(a.fx && a.fx.shadow) || ""}" top=${a.fx && a.fx.top} bottom=${a.fx && a.fx.bottom} vh=${a.fx && a.fx.vh} 行文本=${JSON.stringify((a.fx && a.fx.text) || "")}`);
const s1 = await shoot("focus", 1280, 1600);
const v1 = await ev(READ);
check("L7 1280 档：那一行仍可见、页面横向溢出 0",
  !!v1.fx && v1.fx.visible === true && s1.overflow === 0, `可见=${v1.fx && v1.fx.visible} 溢出=${s1.overflow}`);
const s2 = await shoot("focus", 390, 844);
let pre = await ev(READ);
let acted = "本来就可见";
if (!pre.fx || pre.fx.visible !== true) {
  const hit = await ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
    .find(x => x.offsetParent !== null && /^(论文·知识库|记忆)/.test((x.textContent || "").trim()));
    if (!b) return "none"; b.click(); return (b.textContent || "").replace(/\\s+/g, " ").trim(); })()`);
  acted = `点了"${hit}"`;
  await sleep(1500);
  pre = await ev(READ);
  s2.file = (await shoot("focus_narrow_fix", 390, 844)).file;
}
// 🔴 L8 这一条被**看图**收紧过一次（跑前写死的版本只查 offsetParent + 溢出）。
//    v2 的 390 读数「可见=true」与图 tmp_r205_live/r205live_focus_narrow_fix_390.png 对不上：
//    那颗高亮行贴在视口下沿、只露出上边框——因为记忆清单自己是一个 `max-h-[46vh] overflow-y-auto`
//    的滚动盒（MemoryPanel.tsx:151），而 `scrollIntoView({block:"center"})`（:50）只能把行摆进
//    那个盒子中间，盒子本身却有一半在视口外。offsetParent 非空对这件事完全无感。
//    收紧方向是**加严**（不是放宽）：窄屏也要求矩形落在视口内，与 1280 档的 L6 同一条形状。
check("L8 390 档：高亮行仍可见、整行矩形落在视口内、且横向溢出 0",
  !!pre.fx && pre.fx.visible === true && pre.fx.top >= 0 && pre.fx.bottom <= pre.fx.vh + 4 && s2.overflow === 0,
  `${acted} 可见=${pre.fx && pre.fx.visible} top=${pre.fx && pre.fx.top} bottom=${pre.fx && pre.fx.bottom} vh=${pre.fx && pre.fx.vh} 溢出=${s2.overflow}`);
// 🔴 L8c（轮 206 加的一条**机制**判据，跑前写死在这一轮的文件头里）：命中那一行往上找第一个会滚的
//    祖先 = 清单盒子；修之前它是 `max-h-[46vh] overflow-y-auto`（自己滚 ⇒ overflowPx>0，而盒子本身
//    在窄屏里有一半在视口外 ⇒ scrollIntoView 只把行摆进盒子中间，行仍然看不见）；修之后命中这一趟
//    不打帽子，该由外层面板体来滚（这个盒子 overflowPx≈0，且卡片整块落在视口内）。
//    量机制而不是只量「看得见吗」：线上召回哪几行不可控，命中行恰好排第 2 时改前改后都「看得见」
//    ⇒ 那条 outcome 判据没有分辨力（轮 205 的 390 档就是这么恰好通过的）。清单不足 4 行时如实记
//    「未量到」，不拿一个必然为 0 的 overflowPx 冒充通过。
const box390 = pre.fx && pre.fx.box ? pre.fx.box : null;
if (box390 && box390.rows >= 4) {
  check("L8c 390 档机制：命中这一趟是**外层面板**在滚（清单盒子自身无可滚内容），且整行落在视口内",
    box390.overflowPx === 0 && pre.fx.top >= 0 && pre.fx.bottom <= pre.fx.vh + 4,
    `盒子="${box390.cls}" 自身可滚=${box390.overflowPx}px scrollTop=${box390.scrollTop} 行数=${box390.rows} 卡片 top=${pre.fx.top} bottom=${pre.fx.bottom} vh=${pre.fx.vh}`);
} else {
  notes.push(`L8c 未量到：390 档清单只有 ${box390 ? box390.rows : "?"} 行（不足 4 行 ⇒ 盒子无可滚内容，这条判据在此刻没有分辨力）`);
}
check("L8b 两张图是不同的画面（字节数不同；同一画面重拍不算两个证据）",
  s1.bytes !== s2.bytes, `${path.basename(s1.file)}=${s1.bytes} B｜${path.basename(s2.file)}=${s2.bytes} B`);
check("L9 同屏诚实性：这一轮正文没有悬空角标（[n]/【n】/#paper-* 全 0；前提=no_search=true 那一轮）",
  v1.ascii === 0 && v1.full === 0 && v1.dead === 0 && t2.body.no_search === true,
  `ascii=${v1.ascii} 全角=${v1.full} 死锚点=${v1.dead} 本轮 no_search=${JSON.stringify(t2.body.no_search)}`);

if (cands.length < 2) notes.push("L3 只量到一颗可跳转按钮（线上这一轮只召回一行）⇒ 「换一颗再点高亮跟着换」没量到，不判红只登记");
for (const n of notes) console.log(`  记：${n}`);
console.log(`  已知限制：「库里没有这条」那一支（memory-focus-missing）在这台仪器上量不到（清单只读最近 40 条），由 tests2 的静态判据覆盖`);
console.log(`  图： ${s1.file} ｜ ${s2.file}`);
console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ LIVE_RC=0");
edge.kill(); ws.close();
process.exit(fails.length ? 3 : 0);
