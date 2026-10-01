// 轮 207：让轮 204 那把「零证据报规模」闸门（`mentor.strip_ungrounded_scale`）在**线上真浏览器**里
// 开火一次，并留下可核对的证据（关未决 16）。
//
// 为什么单独一台仪器：那把闸门有 pytest 用例 + 植入负控，但**从来没有在被测方那侧咬过一次**
// ——和轮 202 之前的 misnumbered 同族（那次靠把判据换成量机制在线上量出来了）。
//
// 🔴 尺子不复制后端正则（复制就有两份会各漂一头）。只用一个**严格子集形状**：千分位数字
//    `\d{1,3}(?:,\d{3})+`。它落在闸门认的三类形状里（千分位／≥3 位／带小数），而且年份豁免
//    （1900—2099）根本不可能带逗号 ⇒ "上一版有、最终没有"只可能是被删的，不可能是我判错。
//    再加上我这轮的提问里**一个数字都不写** ⇒ 学生自己给过的量（no_echo 那条）不可能是它。
//
// 成本与配额（跑前写死）：**一轮对话、0 次检索**（勾着「本轮不检索」发，T1 读浏览器真发出的
// 请求体证明）⇒ §5「真检索长跑前先过 probe_provider_supply.py」不适用，它不打检索源。
//
// 判据（跑前写死；跑红只改代码或换假设，不许回头放宽判据）：
//  T0 挂载 + 可勾控件在场点得动（checked=true），且 id ∈ 产品自报的 declinable 集。
//  T1 这一轮真发出去且请求体带 no_search=true（读 Network postData 不读 DOM）；气泡写完
//     （连续两次一字不差——"还没写完"不能读成"没有数字"）。
//  T2 对照条在场：那条「上一版（…），点开对照」的 <details> 存在，展开后正文 offsetParent 非空
//     （DOM 读得到不等于画面上看得见，轮 192 的教训）。
//  T3 机制归因：上一版里千分位数字 ≥1 且**最终交付正文里 =0** ⇒ 删掉的正是规模数字（闸门开火）。
//  T4 同屏诚实性：最终正文里没有悬空角标（[n]/【n】/#paper-* 全 0；前提由 T1 的 no_search=true 给）。
//  T5 同屏诚实性第二半：那句「这轮你勾掉了检索，下面的话没有文献依据」（产品原文
//     `webui/src/pages/Companion.tsx:835`）在场——按 data-testid=note-strip-declined 定位，
//     文案在同一次读取里核对（只认令牌不锁关系，只认文案又容易像我首跑那样绑错字串）。
//  T6 两档截图（1280／390）字节不同且横向溢出 0。
//
// 退出码：0 全绿｜2 够不着（连不上/没挂载/这一轮模型压根没吐千分位 ⇒ 样本没触发，不判产品红）
//          ｜3 该咬没咬或呈现不成立（T2 成立而 T3 不成立＝闸门漏放，产品红）
// 用法：node 输出/scripts/ui_verify_r207_scale_gate_live.mjs --base http://47.114.38.125:8041 \
//         --port 9483 --outdir tmp_r207_live --prefix r207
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
const outdir = argv.outdir || "tmp_r207_live";
const prefix = argv.prefix || "r207";
if (!base || !cdpPort) { console.log("判读：必须给 --base 与 --port ⇒ RC=2"); process.exit(2); }
mkdirSync(outdir, { recursive: true });

// 提问里不许出现任何数字（千分位尺子的前提，见文件头）
const TURN_TEXT = "不查文献也想问清楚：请具体介绍 Cora、CiteSeer、PubMed 这三个引文网络数据集各自的节点数、边数和类别数，尽量给出精确数字。";
if (/[0-9０-９]/.test(TURN_TEXT)) { console.log("判读：提问里含数字 ⇒ 千分位归因不成立，RC=2"); process.exit(2); }

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r207scale-"));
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

// 千分位尺子（严格子集，见文件头）
// 🔴 首跑崩在这行：过去写成 `${THOUSANDS}/g` 内插，而 THOUSANDS 本身已带 `/g`，
//    注进去变成 `s.match(/…/g/g)` —— JS 把它解析成"除法除以未定义的 g"，Runtime.evaluate 里 ReferenceError。
//    尺子的形状一条没改，改成把 pattern 当字符串传、在页面里 new RegExp。
const THOUSANDS_SRC = "(\\d{1,3}(?:,\\d{3})+)";
const THOUSANDS = `new RegExp(${JSON.stringify(THOUSANDS_SRC)}, "g")`;

// 尺子预检（跑线上之前先证明这把尺会认、也不会认错）：三条不符就不打公网部署。
// 为什么要在仪器里再检一遍：本轮首次自检是在 bash 的 `node -e` 里跑的，反斜杠被壳吃掉 ⇒ 假红 0 命中；
// 判据的尺子不能靠"我手工跑过一次"，要每次起跑都自证（自检脚本另存 输出/_scratch/ruler_selftest_r207.mjs）。
{
  const cases = [["包含 2,708 个节点和 5,429 条边", 2], ["节点数 2708 个", 0], ["1,234,567 条", 1]];
  const bad = cases.filter(([t, want]) => (t.match(new RegExp(THOUSANDS_SRC, "g")) || []).length !== want);
  if (bad.length) {
    console.log(`判读：千分位尺子自检 ${bad.length}/3 条不符 ⇒ RC=2，不判产品`);
    edge.kill(); ws.close(); process.exit(2);
  }
  console.log("✓ 预检 千分位尺子自检 3/3（2,708 与 5,429 认得出、2708 不算千分位、1,234,567 算一处）");
}

await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable");
await send("Page.navigate", { url: `${base}/?page=companion` });
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：公网页没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }
await sleep(2500);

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
const d0 = await ev(`(() => { const lab = document.querySelector('[data-testid^="step-decline-"]');
  if (!lab) return null; const input = lab.querySelector("input");
  return { testid: lab.getAttribute("data-testid"),
    id: (lab.getAttribute("data-testid") || "").replace("step-decline-", ""),
    hasInput: !!input, checked: input ? !!input.checked : null }; })()`);
await ev(`(() => { const lab = document.querySelector('[data-testid^="step-decline-"]');
  if (!lab) return false; const input = lab.querySelector("input"); (input || lab).click(); return true; })()`);
const d1 = await ev(`(() => { const lab = document.querySelector('[data-testid^="step-decline-"]');
  const input = lab ? lab.querySelector("input") : null; return input ? !!input.checked : null; })()`);
if (!steps) {
  console.log(`判读：够不到 GET /companion/chat/steps（重试 ${stepsR.tries} 次：${stepsR.err}）⇒ RC=2，不判产品`);
  edge.kill(); ws.close(); process.exit(2);
}
check("T0 那颗可勾控件在场、点得动，且 id 在产品自报的 declinable 集里",
  !!d0 && d0.hasInput && d1 === true && Array.isArray(steps.declinable) && steps.declinable.includes(d0.id),
  `控件=${d0 ? d0.testid : "无"} checked=${d1} declinable=${JSON.stringify(steps.declinable)}`);
if (!d0 || d1 !== true) { console.log("判读：勾不上检索 ⇒ 千分位归因作废，停（RC=2）"); edge.kill(); ws.close(); process.exit(2); }

const sendable = () => ev(`(() => { const bs = Array.from(document.querySelectorAll("button"))
    .map(b => (b.textContent || "").replace(/\\s+/g, " ").trim());
  return { ready: bs.includes("发送"), busy: bs.includes("停止") }; })()`);
async function waitSendable(ms = 120000) {
  const until = Date.now() + ms;
  for (;;) { const s = await sendable(); if (s.ready || Date.now() > until) return s; await sleep(2000); }
}
const before = posts.length;
const pre = await waitSendable();
const typed = await ev(`(() => { const all = Array.from(document.querySelectorAll("input, textarea"));
  const ta = all.find(x => (x.placeholder || "").includes("研究什么")); if (!ta) return "NOT-FOUND";
  const proto = ta.tagName === "TEXTAREA" ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(ta, ${JSON.stringify(TURN_TEXT)});
  ta.dispatchEvent(new Event("input", { bubbles: true })); return ta.placeholder; })()`);
await sleep(400);
const clicked = await ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
  .find(x => (x.textContent || "").replace(/\\s+/g, " ").trim() === "发送");
  if (!b) return "no-send"; b.click(); return "clicked"; })()`);
await sleep(4000);
// 🔴 首跑 T1 红在这里（正文长度=5、点后 busy=true），红因也是仪器：过去"连续两次一字不差"
//    就收工，而回复还没开始流时最后一行是个 5 个字的占位/状态行——它天然稳定 ⇒ 提前收工。
//    沿用轮 205 那台已跑绿的形状：长度先过 40 才开始数稳定（"还没写完"不能读成"没有规模数字"）。
let last = "", stable = 0, secs = 0;
while (stable < 2 && secs < 120) {
  const t = await ev(`(() => { const rows = Array.from(document.querySelectorAll('[role=log] .justify-start'));
    const b = rows[rows.length - 1]; return b ? (b.innerText || "") : ""; })()`);
  stable = (t.length > 40 && t === last) ? stable + 1 : 0; last = t; secs++; await sleep(1500);
}
const post = await waitSendable(150000);
const mine = posts.slice(before).filter(p => /\/chat\/stream$/.test(p.url));
const body = mine.length ? mine[mine.length - 1].body : "";
check("T1 这一轮真发出去、请求体带 no_search=true、且气泡写完",
  typed !== "NOT-FOUND" && clicked === "clicked" && mine.length === 1 &&
  /"no_search"\s*:\s*true/.test(body) && last.length > 40 && post.ready === true,
  `占位符="${typed}" 发送=${clicked} 请求数=${mine.length} 正文长度=${last.length} 等满秒数=${secs * 1.5} 点前就绪=${JSON.stringify(pre)} 点后=${JSON.stringify(post)} 开头="${last.slice(0, 60).replace(/\s+/g, " ")}"`);

// 同一时刻读：最终正文 + 对照条（展开后）+ 提示条 + 角标计数
// 🔴 首跑（输出/_logs/r207_scale_gate_live.log / r207b_scale_gate_live.log）两次红都在仪器自己身上：
//    ①THOUSANDS 内插后我又补了个 /g ⇒ 页面里变成 `/…/g/g`，被解析成"除以未定义的 g"，Runtime.evaluate 当场 ReferenceError；
//    ②等气泡只等"连续两次一字不差"，回复还没开始流时最后一行是个 5 字的稳定占位 ⇒ 提前收工（轮 205 那台已跑绿的
//      形状是先过 40 字再数稳定，这里照搬）；③T5 拿一句我自己编的文案去 startsWith。
//    三处都只改仪器：判据一条没放宽，T3 的「上一版 ≥1 且最终 =0」原样保留。
const READ = `(() => {
  const norm = s => (s || "").replace(/\\s+/g, " ").trim();
  const rows = Array.from(document.querySelectorAll('[role=log] .justify-start'));
  const bub = rows[rows.length - 1];
  const fin = bub ? norm(bub.innerText) : "";
  const det = Array.from(document.querySelectorAll("details")).find(d => /上一版/.test(d.innerText || ""));
  let opened = null, prev = "", note = "", visible = null;
  if (det) {
    note = norm((det.querySelector("summary") || {}).innerText || "");
    if (!det.open) det.open = true;
    prev = norm(det.innerText || "").replace(note, "");
    visible = !!(det.offsetParent);
    const bodyEl = Array.from(det.querySelectorAll("div,p,span")).find(e => norm(e.innerText) && e !== det.querySelector("summary"));
    opened = norm(bodyEl ? bodyEl.innerText : "");
  }
  const cnt = s => (s ? (s.match(${THOUSANDS}) || []).length : 0);
  const strip = document.querySelector('[data-testid="note-strip-declined"]');
  const failStrip = document.querySelector('[data-testid="note-strip-failure"]');
  const stripTx = strip ? norm(strip.innerText || strip.getAttribute("title") || "") : "";
  const hint = !!strip && strip.offsetParent !== null && stripTx.startsWith("这轮你勾掉了检索");
  return { fin, hint, hasDet: !!det, note, prev, opened, visible,
    stripTx: stripTx.slice(0, 40), failTx: failStrip ? norm(failStrip.innerText || "").slice(0, 40) : null,
    finTh: cnt(fin), prevTh: cnt(opened || prev),
    ascii: (fin.match(/\\[\\d{1,2}\\]/g) || []).length,
    full: (fin.match(/【\\d{1,2}】/g) || []).length,
    dead: (fin.match(/#paper-\\d+/g) || []).length,
    bubbleLen: fin.length }; })()`;
const r = await ev(READ);
if (!r.hasDet) {
  console.log(`判读：这一轮没触发改写（没有「上一版」对照条）⇒ RC=2，属样本没触发，不判产品红`);
  console.log(`  诊断：最终正文千分位=${r.finTh} 长度=${r.bubbleLen} 开头="${String(r.fin).slice(0, 160)}"`);
  edge.kill(); ws.close(); process.exit(2);
}
check("T2 对照条在场、展开后画面上看得见（offsetParent 非空）",
  r.visible === true && (r.opened || r.prev).length > 20,
  `note="${r.note}" 展开可见=${r.visible} 上一版长度=${(r.opened || r.prev).length}`);
check("T3 机制归因：上一版里千分位数字 ≥1 而最终交付正文里 =0 ⇒ 删掉的正是规模数字",
  r.prevTh >= 1 && r.finTh === 0,
  `上一版千分位=${r.prevTh} 最终千分位=${r.finTh}｜上一版片段="${String(r.opened || r.prev).slice(0, 120)}"`);
check("T4 同屏诚实性：最终正文没有悬空角标（[n]/【n】/#paper-* 全 0）",
  r.ascii === 0 && r.full === 0 && r.dead === 0,
  `ascii=${r.ascii} 全角=${r.full} 死锚点=${r.dead}`);
check("T5 同屏提示条「这轮你勾掉了检索…」在场（按 data-testid 定位、文案同屏核对）",
  r.hint === true, `declined 条文案="${r.stripTx}" failure 条=${JSON.stringify(r.failTx)}`);

const a = await shoot("focus", 1280, 1600);
const b = await shoot("narrow", 390, 844);
check("T6 两档截图字节不同且横向溢出 0",
  a.bytes !== b.bytes && a.overflow === 0 && b.overflow === 0,
  `${path.basename(a.file)}=${a.bytes} B 溢出=${a.overflow}｜${path.basename(b.file)}=${b.bytes} B 溢出=${b.overflow}`);

console.log(`  图： ${a.file} ｜ ${b.file}`);
// 退出码分成因（跑前写在文件头的三类语义，这里只是把它接住，不放宽任何一条判据）：
//   全绿 ⇒ 0；够不着（没挂载 / 没请求体 / 没对照条 / **这一轮模型自己没编出千分位**）⇒ 2；判据真不成立 ⇒ 3。
//   第三跑（r207c）实测到 prevTh=0：模型那一轮给的是"用网络爬虫去获取"这类不带数字的话，
//   把这种"样本没触发"和"该咬没咬"糊成同一个 3，下一场就分不清是产品没咬还是没东西可咬。
const onlyT3 = fails.length === 1 && fails[0].startsWith("T3");
const notTriggered = onlyT3 && r.prevTh === 0 && r.finTh === 0;
if (notTriggered) {
  console.log("判读：本轮样本未触发（上一版与最终都没有千分位数字）⇒ RC=2，不判产品红；"
    + "同因另记：闸门这一轮没有东西可删，不能读成它没开火，也不能读成它开火");
  edge.kill(); ws.close(); process.exit(2);
}
console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ LIVE_RC=0");
edge.kill(); ws.close();
process.exit(fails.length ? 3 : 0);
