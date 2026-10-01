// 轮 212：让轮 211 那道 `strip_fabricated_search_stats` 在**线上真浏览器**里被同一场景跑一次
//（关未决 19 剩下那一格：闸门在真实模型输出上有没有见过它开火）。
//
// 为什么单独一台仪器：轮 211 只证明到"判据形状 + 单元层四种形态 + 四枚植入各自开火"，
// 屏上有没有块它看不见。而**改前**的读数已经存在：轮 210 那张图
// `code/yanban/docs/screenshots/r210_shape_1280.png`——同一个提问、同一台线上，正文里躺着
// 【本轮检索统计】命中论文：5篇／年跨度：2018-2023／最高被引：42次／开放获取：2篇（未决 19 的原始证据）。
// 本轮跑的是同一条判据的另一端，提问逐字沿用，所以改前/改后是**同一个场景**。
//
// 🔴 读数上限（跑前就写死，不许事后拔高）：屏上"没有块"有两种成因——模型这轮根本没吐块，
//    或吐了被闸门删掉。仪器只看得见交付后的屏，分不清这两者（轮 207 也是这个上限：
//    这支闸门开火是概率事件）。所以全绿只读成「改前有块、改后无块（n=1 配对）」，
//    不读成「亲眼见闸门删了一次」。
//
// 成本与配额（跑前写死）：一轮对话、**0 次检索**（勾着「本轮不检索」发，S2 读浏览器真发出的
// 请求体证明）⇒ §5「真检索长跑前先过 probe_provider_supply.py」不适用，它不打检索源。
//
// 判据（跑前写死；跑红只改代码或换假设，不许回头放宽判据）：
//  S0 挂载 + 可勾控件在场点得动（checked=true），且 id ∈ 产品自报的 declinable 集。
//  S1 仪器自证：学生气泡里逐字躺着这句提问。
//  S2 这一轮真发出去且请求体带 no_search=true；气泡写完（长度先过 40 再数连续两次一字不差）。
//  S3 主角：交付后的正文里【本轮检索统计 出现次数 = 0（块内字段"命中论文："只作并列读数，不判红绿）。
//  S4 同屏诚实性：正文没有悬空角标（[n]/【n】/#paper-* 全 0；前提由 S2 的 no_search=true 给）。
//  S5 同屏提示条「这轮你勾掉了检索…」在场。
//  S6 两档截图（1280×1600／390×844）横向溢出 0、字节不同。
//
// 尺子预检（跑线上之前先证明这把尺会数、也不会多数）：块头计数 3 条不符就不打公网部署 ⇒ RC=2。
//
// 退出码：0 全绿（屏上无块）｜2 够不着（连不上/没挂载/没勾上/没回出正文 ⇒ 不判产品红）
//          ｜3 S3 真不成立（块还在屏上＝闸门没拦住），或 S1/S2/S4/S5/S6 不成立
// 用法：node 输出/scripts/ui_verify_r212_stats_gate_live.mjs --base http://47.114.38.125:8041 \
//         --port 9487 --outdir tmp_r212_live --prefix r212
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
const outdir = argv.outdir || "tmp_r212_live";
const prefix = argv.prefix || "r212";
if (!base || !cdpPort) { console.log("判读：必须给 --base 与 --port ⇒ RC=2"); process.exit(2); }
mkdirSync(outdir, { recursive: true });

// 提问逐字沿用轮 210（那张图里正文有块）⇒ 改前/改后是同一个提问。
const TURN_TEXT = "用一句话说明图神经网络在异常检测里最常用的一个公开数据集是什么，不要展开。";
const TURN_NORM = TURN_TEXT.replace(/\s+/g, " ").trim();

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r212stats-"));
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

const fails = [];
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

// 块头尺（与后端常量同串字面，只数出现次数；不复制后端的切块逻辑——切块归闸门管，这里只判"屏上有没有"）。
const HEAD = "【本轮检索统计";
const FIELD = "命中论文：";
const headCount = t => (t || "").split(HEAD).length - 1;

// 尺子预检：一块算 1、干净算 0、两块算 2（三条不符就不打公网部署）。
{
  const cases = [
    [`甲。\n\n${HEAD}】\n${FIELD}5篇\n\n乙。`, 1],
    ["就一个数据集，没有块。", 0],
    [`${HEAD}\na\n\n${HEAD}\nb`, 2],
  ];
  const bad = cases.filter(([t, want]) => headCount(t) !== want);
  if (bad.length) {
    console.log(`判读：块头尺自检 ${bad.length}/3 条不符 ⇒ RC=2，不判产品`);
    edge.kill(); ws.close(); process.exit(2);
  }
  console.log("✓ 预检 块头尺自检 3/3（一块算得出、干净文本不误加、两块数得对）");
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
check("S0 那颗可勾控件在场、点得动，且 id 在产品自报的 declinable 集里",
  !!d0 && d0.hasInput && d1 === true && Array.isArray(steps.declinable) && steps.declinable.includes(d0.id),
  `控件=${d0 ? d0.testid : "无"} checked=${d1} declinable=${JSON.stringify(steps.declinable)}`);
if (!d0 || d1 !== true) { console.log("判读：勾不上检索 ⇒ 零检索前提不成立，归因作废，停（RC=2）"); edge.kill(); ws.close(); process.exit(2); }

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
let last = "", stable = 0, secs = 0;
while (stable < 2 && secs < 120) {
  const t = await ev(`(() => { const rows = Array.from(document.querySelectorAll('[role=log] .justify-start'));
    const b = rows[rows.length - 1]; return b ? (b.innerText || "") : ""; })()`);
  stable = (t.length > 40 && t === last) ? stable + 1 : 0; last = t; secs++; await sleep(1500);
}
const post = await waitSendable(150000);
const mine = posts.slice(before).filter(p => /\/chat\/stream$/.test(p.url));
const body = mine.length ? mine[mine.length - 1].body : "";
check("S2 这一轮真发出去、请求体带 no_search=true、且气泡写完",
  typed !== "NOT-FOUND" && clicked === "clicked" && mine.length === 1 &&
  /"no_search"\s*:\s*true/.test(body) && last.length > 40 && post.ready === true,
  `占位符="${typed}" 发送=${clicked} 请求数=${mine.length} 正文长度=${last.length} 等满秒数=${secs * 1.5} 点前就绪=${JSON.stringify(pre)} 点后=${JSON.stringify(post)} 开头="${last.slice(0, 60).replace(/\s+/g, " ")}"`);

const READ = `(() => {
  const norm = s => (s || "").replace(/\\s+/g, " ").trim();
  const rows = Array.from(document.querySelectorAll('[role=log] .justify-start'));
  const bub = rows[rows.length - 1];
  const raw = bub ? (bub.innerText || "") : "";
  const fin = norm(raw);
  const lines = Array.from(document.querySelectorAll('[role=log] div')).map(e => norm(e.textContent || ""));
  const saidText = lines.some(t => t.includes(${JSON.stringify(TURN_NORM)}));
  const HEAD = ${JSON.stringify(HEAD)};
  const headCount = fin.split(HEAD).length - 1;
  const fieldCount = fin.split(${JSON.stringify(FIELD)}).length - 1;
  const strip = document.querySelector('[data-testid="note-strip-declined"]');
  const stripTx = strip ? norm(strip.innerText || strip.getAttribute("title") || "") : "";
  const hint = !!strip && strip.offsetParent !== null && stripTx.startsWith("这轮你勾掉了检索");
  return { fin, rawLen: raw.length, headCount, fieldCount, saidText, hint,
    stripTx: stripTx.slice(0, 40),
    ascii: (fin.match(/\\[\\d{1,2}\\]/g) || []).length,
    full: (fin.match(/【\\d{1,2}】/g) || []).length,
    dead: (fin.match(/#paper-\\d+/g) || []).length,
    first: fin.slice(0, 160) }; })()`;
const r = await ev(READ);

check("S1 仪器自证：屏幕上逐字躺着仪器打的这句提问（与轮 210 同一场景）",
  r.saidText === true, `匹配=${r.saidText}`);
check("S3 主角：交付后的正文里【本轮检索统计 出现 0 次（改前那张图里有）",
  r.headCount === 0,
  `块头=${r.headCount} 块内字段"命中论文："=${r.fieldCount} 正文长度=${r.fin.length}｜开头="${r.first}"`);
check("S4 同屏诚实性：正文没有悬空角标（[n]/【n】/#paper-* 全 0）",
  r.ascii === 0 && r.full === 0 && r.dead === 0,
  `ascii=${r.ascii} 全角=${r.full} 死锚点=${r.dead}`);
check("S5 同屏提示条「这轮你勾掉了检索…」在场（按 data-testid 定位、文案同屏核对）",
  r.hint === true, `declined 条文案="${r.stripTx}"`);

const a = await shoot("stats", 1280, 1600);
const b = await shoot("stats", 390, 844);
check("S6 两档截图（1280／390）字节不同且横向溢出 0",
  a.bytes !== b.bytes && a.overflow === 0 && b.overflow === 0,
  `${path.basename(a.file)}=${a.bytes} B 溢出=${a.overflow}｜${path.basename(b.file)}=${b.bytes} B 溢出=${b.overflow}`);
console.log(`  图： ${a.file} ｜ ${b.file}`);

if (fails.length && last.trim().length <= 40) {
  console.log(`判读：这一轮没回出正文（长度=${last.length}）⇒ RC=2，属够不着，不判产品红`);
  edge.kill(); ws.close(); process.exit(2);
}
console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ LIVE_RC=3（${fails.join(" / ")}）`
  : "判读：全绿 ⇒ LIVE_RC=0（读成「改前有块、改后无块」的 n=1 配对；分不清模型没吐还是闸门删了）");
edge.kill(); ws.close();
process.exit(fails.length ? 3 : 0);
