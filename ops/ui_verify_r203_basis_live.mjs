// 轮 203：计数条的「这一轮」语义在**线上那台浏览器**里真点一次（关未决 13）。
//
// 为什么要单独一台仪器：轮 199 那 13 条判据跑在**桩掉检索与 LLM 的本地夹具**上，它读的是
// 夹具自带的期望文件（`_r183_fixture_expect.json`）——对线上那份什么都没说。未决 13 登记的
// 正是这个空格：「部署过 ≠ 在那台机器上验过」。这台仪器不打夹具，直接打公网部署。
//
// 成本与配额（跑前写死，不事后找理由）：1 次模型调用、**0 次检索**（那一轮就是勾掉检索发的），
// 因此 §5 那条「真检索长跑前先过 probe_provider_supply.py」在这台仪器上不适用——它不打检索源。
//
// 判据（跑前写死；跑红只改代码或换假设，不许回头放宽判据）：
//  L0 挂载：公网 URL 打开 companion 页，composer 上方那颗可勾控件在场，且它的 id
//     ∈ 产品自己给的 `GET /companion/chat/steps` 的 declinable 集（两处一致，前端不自己判「能不能勾」）。
//  L1 哨兵：勾上之后 checked=true，而且**在点「发送」之前**不许有任何 /chat/stream 请求出去。
//  L2 请求体：`Network.requestWillBeSent` 里那颗 POST /companion/chat/stream 的 postData
//     真的带 no_search=true（读浏览器真发出去的字节，不读 DOM、不我自己重算）。
//  L3 后端真相：`Network.getResponseBody` 取回整条 SSE 文本，其中带 evidence_basis 的那个对象
//     的五个轮级键全为 null、两格项目级为整数（🔴 不拿屏上的字给自己作证）。
//  L4 呈现：那一行仍在且**仍恰好七格**（整行消失不算"未记录"）；五个轮级格显示「未记录」，
//     两格项目级显示整数 —— 同屏正向对照，缺了它 L4 会被"根本没读到"糊过去。
//  L5 徽章：`[data-testid=note-strip-declined]` 可见，且它的 title 逐字等于这一轮 SSE 的 search_note。
//  L9 引用诚实性（部署之后补的一条；判线派生自 mentor 的两种括号）：这一轮屏上那颗气泡的正文里
//     既不许有 `[1]` 也不许有全角 `【1】`，且气泡内一颗 `#paper-*` 死锚点都不许有。
//     前提不是我自己猜"这轮没论文"：同一轮 SSE 的 `evidence_basis.search_stored` 为 null（本轮没发过检索），
//     所以任何数字角标都指向不存在的东西。🔴 这条的形状就是轮 203 从截图里看到的那个缺陷
//     （正文写着「常用数据集【1】【2】【3】」），而它当时能出厂正是因为只有一处认 ASCII 括号。
//     取的是**屏上那颗气泡的 innerText**（出厂缺陷就是在这一层被用户看见的），并且先等文本连续两次
//     相同再判——不然"还没写完"会被读成"没有角标"。读不到气泡 ⇒ RC=2，不判产品。
//  L6 1280 档：该行可见、页面横向溢出 0 → 图 r203live_declined_1280.png。
//  L7 390 档：重设视口后该行仍可见、溢出 0 → 图 r203live_declined_390.png；两图字节不同（同一画面重拍不算两个证据）。
//
// 用法：node 输出/scripts/ui_verify_r203_basis_live.mjs --base http://47.114.38.125:8041 \
//          --port 9473 --outdir tmp_r203_live --prefix r203live
// 退出码：0 全绿｜2 连不上/没挂载/够不到 SSE｜3 有判据不成立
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
const outdir = argv.outdir || "tmp_r203_live";
const prefix = argv.prefix || "r203live";
if (!base || !cdpPort) { console.log("判读：必须给 --base 与 --port ⇒ RC=2"); process.exit(2); }
mkdirSync(outdir, { recursive: true });

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r203live-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1600", "about:blank"], { stdio: "ignore" });

let version = null;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); break; }
  catch { await sleep(500); }
}
if (!version) { console.log(`判读：连不上 CDP :${cdpPort} ⇒ RC=2`); edge.kill(); process.exit(2); }
const page = (await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json())
  .find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0; const pending = new Map();

// 网络侧的两条通道：发出的请求体（L2）+ 完整响应体（L3/L5 的后端真相）。
const streamReqs = [];       // {requestId, postData, finished}
let streamBody = "";         // 整条 SSE 文本
let streamReqId = null;
ws.onmessage = e => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) {
    const { res, rej } = pending.get(m.id); pending.delete(m.id);
    m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result);
    return;
  }
  if (m.method === "Network.requestWillBeSent") {
    const r = m.params && m.params.request;
    if (r && r.method === "POST" && /\/companion\/chat\/stream$/.test(r.url || "")) {
      const rec = { requestId: m.params.requestId, postData: String(r.postData || ""), finished: false };
      streamReqs.push(rec);
    }
  }
  if (m.method === "Network.loadingFinished") {
    const rec = streamReqs.find(x => x.requestId === m.params.requestId);
    if (rec) { rec.finished = true; streamReqId = rec.requestId; }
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

const fails = [];
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "✓" : "✗"} ${name}${detail ? "｜" + detail : ""}`);
  if (!ok) fails.push(name);
};

await send("Network.enable");
// 🔴 后端真相的通道要在导航之前挂进页面里：一条还没闭合的 SSE 用 Network.getResponseBody 是取不到的
//    （轮 203 runC 就是这么 RC=2 的——屏已经到"未记录"了，我却拿不到 meta 帧，那是仪器够不着，不是产品没给）。
//    这里把产品自己要读的那条流 tee 成两股：一股原样交还给产品（不改行为），一股在页面里累计成 window.__sse。
//    取的是**浏览器真收到的字节**，不是 DOM 上的字，所以它仍是独立于呈现的一路证据。
await send("Page.enable");
await send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => {
  const orig = window.fetch.bind(window);
  window.__sse = "";
  window.__sseErr = "";
  window.fetch = async (...args) => {
    const resp = await orig(...args);
    try {
      const u = (args[0] && args[0].url) || String(args[0] || "");
      if (/\\/companion\\/chat\\/stream$/.test(u) && resp && resp.body) {
        const [a, b] = resp.body.tee();
        (async () => {
          const rd = b.getReader(), dec = new TextDecoder();
          for (;;) { const { done, value } = await rd.read(); if (done) break; window.__sse += dec.decode(value, { stream: true }); }
        })();
        return new Response(a, { status: resp.status, statusText: resp.statusText, headers: resp.headers });
      }
    } catch (e) { window.__sseErr = String(e); }
    return resp;
  }; })()` });
await send("Page.navigate", { url: `${base}/?page=companion` });
await sleep(6000);

// 计数条那一格一格的读数：🔴 每格里先有一颗「·」的 span（Companion.tsx:768），
//    所以不能拿 children.length===1 当"这是一格"——那样七格里会数出 0 格（轮 203 首跑 L4/L6 就是这么红的，
//    红在仪器自己的选择器上，不是产品少了那一行）。认的是「格内直接挂着 <b>（数字）或 <i>（未记录）」这一颗。
const STRIP = `(() => {
  const el = document.querySelector('[data-testid="evidence-basis"]');
  if (!el) return null;
  const cells = Array.from(el.querySelectorAll("span")).filter(s => s.querySelector(":scope > b, :scope > i"));
  const rr = el.getBoundingClientRect();
  return { count: cells.length, vis: el.offsetParent !== null, width: Math.round(rr.width),
    cells: cells.map(s => ({ label: (s.textContent || "").replace(/\\s+/g, " ").trim(),
      num: !!s.querySelector("b"),
      value: s.querySelector("b") ? s.querySelector("b").textContent.trim() : "未记录" })),
    text: (el.innerText || "").replace(/\\s+/g, " ").slice(0, 300) }; })()`;

const DECLINE = `(() => {
  const lab = document.querySelector('[data-testid^="step-decline-"]');
  if (!lab) return null;
  const input = lab.querySelector("input");
  return { testid: lab.getAttribute("data-testid"),
    id: lab.getAttribute("data-testid").replace("step-decline-", ""),
    text: (lab.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 40),
    checked: input ? !!input.checked : null,
    hasInput: !!input }; })()`;

// 🔴 按占位符定位，不按「页面上第几个 input」：那一颗占位符是「说说你想研究什么…」，
//    而意图卡/抽取列/搜笔记里还有别的 input（Companion.tsx:965/972/1239/1544）。
//    轮 199b 那次旧仪器就是靠位置定位，结果一条消息都没发出去（判据全红是仪器自己的错）。
const setComposer = txt => ev(`(() => {
  const all = Array.from(document.querySelectorAll("input, textarea"));
  const ta = all.find(x => (x.placeholder || "").includes("研究什么"));
  if (!ta) return "NOT-FOUND:" + JSON.stringify(all.map(x => (x.placeholder || x.type || x.tagName).slice(0, 20)));
  const proto = ta.tagName === "TEXTAREA" ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(ta, ${JSON.stringify(txt)});
  ta.dispatchEvent(new Event("input", { bubbles: true }));
  return ta.placeholder + "|len=" + ta.value.length; })()`);

const clickDecline = () => ev(`(() => {
  const lab = document.querySelector('[data-testid^="step-decline-"]');
  if (!lab) return false;
  const input = lab.querySelector("input");
  (input || lab).click();
  return true; })()`);

const clickSend = () => ev(`(() => {
  const b = Array.from(document.querySelectorAll("button"))
    .find(x => (x.textContent || "").trim() === "发送");
  if (!b) return "no-send";
  if (b.disabled) return "send-disabled";
  b.click(); return "clicked"; })()`);

const shoot = async (name, w, h) => {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(1200);
  const overflow = await ev(`(() => { const d = document.documentElement;
    return Math.max(0, d.scrollWidth - d.clientWidth); })()`);
  const shot = await send("Page.captureScreenshot", { format: "png" });
  const file = path.join(outdir, `${prefix}_${name}_${w}.png`);
  writeFileSync(file, Buffer.from(shot.data, "base64"));
  return { file, bytes: statSync(file).size, overflow };
};

const TURN_TEXT = "用一句话说明图神经网络在异常检测里最常用的一个公开数据集是什么，不要展开。";

// ---- L0 挂载 + 两处一致（可勾集合由后端给）----
let steps = null;
try {
  steps = await (await fetch(`${base}/companion/chat/steps`, { signal: AbortSignal.timeout(15000) })).json();
} catch (e) { console.log(`判读：GET /companion/chat/steps 没拿到（${e.message}）⇒ RC=2`); edge.kill(); process.exit(2); }
const d0 = await ev(DECLINE);
check("L0 公网页挂上了那颗可勾控件，且它的 id 在产品自报的 declinable 集里",
  !!d0 && d0.hasInput && Array.isArray(steps.declinable) && steps.declinable.includes(d0.id),
  `控件=${d0 ? d0.testid + "/" + d0.text : "无"} declinable=${JSON.stringify(steps.declinable)}`);

// ---- L1 勾上 + 发送前没有请求 ----
const clicked = await clickDecline();
const d1 = await ev(DECLINE);
const placeholder = await setComposer(TURN_TEXT);
await sleep(500);
check("L1 勾上之后 checked=true，且点发送之前一条 /chat/stream 都没出去",
  clicked === true && d1 && d1.checked === true && streamReqs.length === 0,
  `checked=${d1 ? d1.checked : "?"} 已发请求=${streamReqs.length}｜占位符=${placeholder}`);

// ---- L2 真发出去的请求体 ----
const sendRes = await clickSend();
await sleep(4000);
const post = streamReqs.length ? streamReqs[0].postData : "";
let sentBody = {};
try { sentBody = JSON.parse(post || "{}"); } catch { /* 判据会红，detail 里给原文 */ }
check("L2 浏览器真发出去的请求体带 no_search=true（读 Network 的 postData，不读 DOM）",
  sendRes === "clicked" && streamReqs.length === 1 && sentBody.no_search === true,
  `发送=${sendRes} 请求数=${streamReqs.length} no_search=${JSON.stringify(sentBody.no_search)} len=${post.length}`);

// ---- 等「浏览器真收到的那段流里出现 evidence_basis」（线上要跑模型，给到 240s）----
// 🔴 够不到就判 RC=2 并交出诊断，绝不把"仪器读不到"降级成"屏上有未记录所以通过"，也不判成产品红。
const deadline = Date.now() + 240000;
let strip = null;
while (Date.now() < deadline) {
  streamBody = String(await ev("window.__sse || ''"));
  if (!streamBody.includes("evidence_basis") && streamReqId) {
    // 备用通道：流闭合之后 CDP 也能取到同一份响应体（runB 走的就是这条）。
    try {
      const rb = await send("Network.getResponseBody", { requestId: streamReqId });
      const got = rb.base64Encoded ? Buffer.from(rb.body, "base64").toString("utf-8") : String(rb.body || "");
      if (got.length > streamBody.length) streamBody = got;
    } catch { /* 还没闭合，继续等 */ }
  }
  if (streamBody.includes("evidence_basis")) { /* 流已开，继续等齐 */ }
  strip = await ev(STRIP);
  // 🔴 要同时等到「后端那句 search_note 进了浏览器」+「屏上出现未记录」才收手：
  //    runD 一拿到 evidence_basis 就 break，结果后面那帧 search_note 还没到，L5 假红成"产品没给徽章"。
  const screenReady = !!strip && strip.cells.some(c => c.value === "未记录");
  if (streamBody.includes("evidence_basis") && streamBody.includes("search_note") && screenReady) break;
  await sleep(3000);
}
const diag = await ev("JSON.stringify({len: (window.__sse||'').length, err: window.__sseErr||'', strip: !!document.querySelector('[data-testid=evidence-basis]')})");
if (!streamBody.includes("evidence_basis")) {
  console.log(`判读：两条通道都没拿到带 evidence_basis 的流字节（屏上那一行的状态另行核对）⇒ RC=2，不判产品｜诊断=${diag}`);
  edge.kill(); process.exit(2);
}

// 从 SSE 文本里把带 evidence_basis / search_note 的那个对象挖出来（递归，不假设帧的顺序与嵌套）。
const findKey = (obj, key, acc = []) => {
  if (obj && typeof obj === "object") {
    if (Object.prototype.hasOwnProperty.call(obj, key)) acc.push(obj[key]);
    for (const v of Object.values(obj)) findKey(v, key, acc);
  }
  return acc;
};
const frames = streamBody.split(/\r?\n/).filter(l => l.startsWith("data:"))
  .map(l => { try { return JSON.parse(l.slice(5).trim()); } catch { return null; } })
  .filter(Boolean);
const basisList = [];
for (const f of frames) findKey(f, "evidence_basis", basisList);
const noteList = [];
for (const f of frames) findKey(f, "search_note", noteList);
const TURN_KEYS = ["search_engine_returned", "search_stored", "off_topic_dropped", "query_variants", "search_ms"];
const PROJ_KEYS = ["library_pdfs", "library_abstracts"];
// 🔴 屏上那一行的字是中文标签（Companion.tsx:759-765），不是后端键名——上一版拿英文键去 includes
//    屏上的字，七格明明在场却数出"轮级=[] 项目级=[]"。标签与键各自列一份，别指望它们同名。
const TURN_LABELS = ["引擎返回", "入库", "滤除", "查询串", "检索耗时"];
const PROJ_LABELS = ["库内 PDF", "库内摘要"];
const basis = basisList.length ? basisList[basisList.length - 1] : null;

// ---- L3 后端自己的真相 ----
check("L3 这一轮后端给的 evidence_basis：五个轮级键全 null、两格项目级是整数（读 SSE 响应体，不读屏）",
  !!basis && TURN_KEYS.every(k => basis[k] === null) && PROJ_KEYS.every(k => Number.isInteger(basis[k])),
  basis ? JSON.stringify(basis) : `帧数=${frames.length} 命中 evidence_basis=${basisList.length}`);

// ---- L4 呈现（含同屏正向对照）----
strip = await ev(STRIP);
const turnCells = (strip ? strip.cells : []).filter(c => TURN_LABELS.some(k => c.label.includes(k)));
const projCells = (strip ? strip.cells : []).filter(c => PROJ_LABELS.some(k => c.label.includes(k)));
check("L4 那一行仍在且恰好七格：五格「未记录」＋两格项目级仍是整数（同屏正向对照）",
  !!strip && strip.vis && strip.count === 7 && turnCells.length === 5 &&
  turnCells.every(c => c.value === "未记录" && !c.num) && projCells.length === 2 &&
  projCells.every(c => c.num && /^\d+$/.test(c.value)),
  strip ? `七格=${strip.count} vis=${strip.vis} 轮级=${JSON.stringify(turnCells.map(c => c.value))} 项目级=${JSON.stringify(projCells.map(c => c.value))}` : "那一行不在屏上");

// ---- L5 徽章与后端那句话同源 ----
const badge = await ev(`(() => { const b = document.querySelector('[data-testid="note-strip-declined"]');
  return b ? { vis: b.offsetParent !== null, text: (b.innerText || "").replace(/\\s+/g, " ").trim(),
    title: b.getAttribute("title") || "" } : null; })()`);
const note = noteList.length ? String(noteList[noteList.length - 1]) : "";
check("L5 那颗「勾掉了」徽章可见，且它的 title 逐字等于这一轮 SSE 的 search_note",
  !!badge && badge.vis && note !== "" && badge.title === note,
  `badge=${badge ? JSON.stringify(badge).slice(0, 150) : "无"} sse_note=${JSON.stringify(note).slice(0, 120)}`);

// ---- L9 引用诚实性：屏上那颗气泡里不许有任何数字角标（[n] 与 【n】 都算）----
const BUBBLE = `(() => { const rows = document.querySelectorAll('[role=log] .justify-start');
  const last = rows[rows.length - 1]; if (!last) return null;
  const t = (last.innerText || '').replace(/\\s+/g, ' ').trim();
  return { n: rows.length, len: t.length, text: t.slice(0, 260),
    ascii: (t.match(/\\[\\d{1,2}\\]/g) || []).length,
    full: (t.match(/【\\d{1,2}】/g) || []).length,
    dead: last.querySelectorAll('a[href^="#paper-"]').length }; })()`;
let bubble = null, prevText = "";
for (let i = 0; i < 40; i++) {
  bubble = await ev(BUBBLE);
  const cur = bubble ? bubble.text : "";
  if (cur && cur === prevText) break;   // 连续两次一字不差 ⇒ 这一句写完了
  prevText = cur;
  await sleep(3000);
}
if (!bubble || !bubble.len) {
  console.log(`判读：屏上取不到那颗气泡的正文 ⇒ RC=2，不判产品｜bubble=${JSON.stringify(bubble)}`);
  edge.kill(); process.exit(2);
}
check("L9 这一轮屏上正文不含任何数字角标（[n] 与 【n】 都不许有）、也没有 #paper-* 死锚点",
  bubble.ascii === 0 && bubble.full === 0 && bubble.dead === 0 && !!basis && basis.search_stored === null,
  `角标 ascii=${bubble.ascii} 全角=${bubble.full} 死锚点=${bubble.dead} 本轮 search_stored=${basis ? JSON.stringify(basis.search_stored) : "?"}｜正文=${JSON.stringify(bubble.text).slice(0, 200)}`);

// ---- L6/L7 两档视口 + 两张图 ----
const s1 = await shoot("declined", 1280, 1600);
const v1 = await ev(STRIP);
check("L6 1280 档：那一行可见、七格、页面横向溢出 0",
  !!v1 && v1.vis && v1.count === 7 && s1.overflow === 0, `vis=${v1 && v1.vis} 溢出=${s1.overflow}`);
const s2 = await shoot("declined", 390, 844);
const v2 = await ev(STRIP);
check("L7 390 档：重设视口后那一行仍可见、不撑破视口、溢出 0",
  !!v2 && v2.vis && v2.width <= 390 && s2.overflow === 0, `w=${v2 && v2.width} 溢出=${s2.overflow}`);
check("L8 两张图是不同的画面（字节数不同；同一画面重拍两张不算两个证据）",
  s1.bytes !== s2.bytes, `${s1.file}=${s1.bytes} B｜${s2.file}=${s2.bytes} B`);

console.log(`  图： ${s1.file} ｜ ${s2.file}`);
console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
await send("Browser.close").catch(() => {});
edge.kill();
process.exit(fails.length ? 3 : 0);
