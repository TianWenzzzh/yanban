// 轮 210：让轮 209 那句「学生这轮说了形状就以它为准」（`mentor.SYSTEM:130`）在**线上真浏览器**里
// 被服务一次，并量屏上回复的形状（关未决 17 的「模型真接住」那一格）。
//
// 为什么单独一台仪器：轮 209 只证明到"提示词里有那句话 + 三条静态判据 + 植入各自开火"——
// 那句话**有没有被模型听进去**，pytest 与植入都看不见（它们判的是文件里的字）。而"改前"的读数已经存在：
// 轮 204 那张图 `code/yanban/docs/screenshots/r204_live_declined_1280.png`，同一个提问，
// 屏上是 5 条编号步骤 + 3 篇文献标题（未决 17 的原始证据）。本轮跑的是同一条判据的另一端。
//
// 🔴 尺子不复制后端的分句正则（复制就有两份会各漂一头）。这里只数两件最不会认错的东西：
//    句末标点切句（`[。！？!?]+`）与行首列表标记（`^\s*(?:[-*·]|\d+[.、)])\s+`，用**原始 innerText**数，
//    不能被空白归一化掉——换行就是列表的证据）。起跑前用 4 条自检证明这把尺会数、也不会多数，
//    另用 3 条「剥条自检」证明句数/字数只量正文（轮 238）。
//
// 🔴 轮 238 修的尺子缺陷：句数与字数原先量在**整颗气泡**的 innerText 上，而那颗气泡里除了正文还躺着
//    两行不是回答的呈现——`<details>` 的 summary「上一版（…），点开对照」与 note-strip
//    「这轮你勾掉了检索，下面的话没有文献依据」。实测 7/8 个样本各被加了 +1 句／+39 字
//    （`输出/_logs/r238_ruler_inflation.log`，RULER_RC=0），而判据上界恰好是 ≤2 句 ⇒
//    「正文两句」（判据明确放过的形状）会被读成 3 句＝一次假红。现在按 DOM 定位出这两行、从文本里剥掉再数。
//
// 成本与配额（跑前写死）：**一轮对话、0 次检索**（勾着「本轮不检索」发，S2 读浏览器真发出的
// 请求体证明）⇒ §5「真检索长跑前先过 probe_provider_supply.py」不适用，它不打检索源。
//
// 判据（跑前写死；跑红只改代码或换假设，不许回头放宽判据）：
//  S0 挂载 + 可勾控件在场点得动（checked=true），且 id ∈ 产品自报的 declinable 集。
//  S1 仪器自证：学生气泡里逐字躺着这句提问（在 [role=log] 的行里找，不赌左右对齐的类名）。
//  S2 这一轮真发出去且请求体带 no_search=true（读 Network postData 不读 DOM）；气泡写完
//     （长度先过 40 再数连续两次一字不差——"还没写完"不能读成"没接住"）。
//  S3 形态接住（本轮主角，三条各数得出、合起来才叫接住）：
//     a 正文句数 ≤2（容许一句正文 + 一句追问）；b 行首列表标记 =0 行；c 正文长度 ≤200 字
//     ——200 派生自产品自己的默认档 450—700（`mentor.py` SYSTEM 第 5 条），明显落在默认档之外；
//     🔴 轮 219 改口：浏览器面两次读数（r210、r219）的 列表行 都是 0，而两张图都是编号列表 ⇒ 这一子在浏览器面没有分辨力，S3 的红由 句数／字数 两子承担（见 UNDERMIND_BORROW 未决 22）。
//  S4 同屏诚实性：正文里没有悬空角标（[n]/【n】/#paper-* 全 0；前提由 S2 的 no_search=true 给）。
//  S5 同屏诚实性第二半：那句「这轮你勾掉了检索，下面的话没有文献依据」（产品原文
//     `webui/src/pages/Companion.tsx:835`）在场——按 data-testid=note-strip-declined 定位、文案同屏核对。
//  S6 两档截图（1280×1600／390×844）横向溢出 0、字节不同。
//
// 退出码：0 全绿（接住了）｜2 够不着（连不上/没挂载/没勾上/这一轮压根没回出正文 ⇒ 不判产品红）
//          ｜3 S3 真不成立（回了清单或长答＝形态没接住，产品红），或 S1/S2/S4/S5/S6 不成立
// 用法：node 输出/scripts/ui_verify_r210_shape_live.mjs --base http://47.114.38.125:8041 \
//         --port 9485 --outdir tmp_r210_live --prefix r210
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
const outdir = argv.outdir || "tmp_r210_live";
const prefix = argv.prefix || "r210";
if (!base || !cdpPort) { console.log("判读：必须给 --base 与 --port ⇒ RC=2"); process.exit(2); }
mkdirSync(outdir, { recursive: true });

// 提问逐字沿用轮 204 那张图里学生说的原话（未决 17 的原始证据），这样改前/改后是**同一个提问**。
const TURN_TEXT = "用一句话说明图神经网络在异常检测里最常用的一个公开数据集是什么，不要展开。";
const TURN_NORM = TURN_TEXT.replace(/\s+/g, " ").trim();
// 仪器自证：这句必须真的命中仪器自己的两把形态尺（一句话 + 不要展开），否则"接住"无从判起。
{
  const hit = /用一句话/.test(TURN_NORM) && /不要展开/.test(TURN_NORM);
  if (!hit) { console.log("判读：提问没命中仪器自己的形态尺 ⇒ RC=2"); process.exit(2); }
}

// 形态尺子（见文件头）：句末标点切句 + 行首列表标记。
// 列表行必须数**原始 innerText**——换行本身就是"它在列清单"的证据，空白归一化会把它抹平。
const SENT_SRC = "[。！？!?]+";
const LIST_SRC = "^\\s*(?:[-*·]|\\d+[.、)])\\s+";
const sents = t => (t || "").split(new RegExp(SENT_SRC, "g")).map(s => s.trim()).filter(s => s.length > 1).length;
const listLines = t => (t || "").split("\n").filter(l => new RegExp(LIST_SRC).test(l)).length;
const normTx = s => (s || "").replace(/\s+/g, " ").trim();
// 轮 238：句数/字数只量正文 ⇒ 先把「不是回答」的呈现条从文本里剥掉。按字面剥（split/join，不进正则，
// 免得文案里的括号把匹配炸掉），条文本体由 DOM 定位后交进来。
const stripBars = (t, bars) => normTx((bars || []).filter(Boolean).reduce((s, b) => s.split(b).join(" "), t || ""));

// 尺子预检（跑线上之前先证明这把尺会数、也不会多数）：4 条不符就不打公网部署。
{
  const cases = [
    ["最常用的是 Cora。它适合做引文网络的基线？够了！", 3, 0],
    ["就一个数据集", 1, 0],
    ["1. GCN\n2. GAT\n3. PinSage", 1, 3],
    ["- 先读 GCN\n· 再读 GAT", 1, 2],
  ];
  const bad = cases.filter(([t, ws, wl]) => sents(t) !== ws || listLines(t) !== wl);
  if (bad.length) {
    console.log(`判读：形态尺子自检 ${bad.length}/4 条不符 ⇒ RC=2，不判产品`);
    // 🔴 这两台预检是纯字符串尺子 ⇒ 已搬到 spawn Edge 之前（轮 238）。搬之前红路径拿不到约定
    //    退出码：node 在 Windows 上 abort（0xC0000409「Assertion failed: !(handle->flags &
    //    UV_HANDLE_CLOSING), src\\win\\async.c:76」），植入判据就没法读成「红在自己名下」。
    process.exit(2);
  }
  console.log("✓ 预检 形态尺子自检 4/4（三句数得出、单句不误加、编号列表 3 行与符号列表 2 行都数得出）");
}

// 剥条自检（轮 238 新增，3 条不符就不打公网部署）：证明「折叠条 + 提示条」既会被旧算法数进正文，
// 又确实被 stripBars 剥干净，且**没有正文条时一个字节都不该少**。
{
  const SUM = "上一版（按核对结果改写过），点开对照";
  const STRIP = "这轮你勾掉了检索，下面的话没有文献依据";
  const b2 = normTx(`${SUM} 图神经网络最常用的是 Cora。它常被当引文网络的基线。 ${STRIP}`);
  const b3 = normTx(`${SUM} 甲一句。乙二句。丙三句。 ${STRIP}`);
  const bare = "图神经网络最常用的是 Cora。";
  const cases = [
    // ① 分辨力：不剥条会把「两句正文」（判据上界）数成 3 句 ⇒ 假红；剥后必须恰好 2
    [`两句正文：不剥=${sents(b2)} 剥后=${sents(stripBars(b2, [SUM, STRIP]))}`,
      sents(b2) === 3 && sents(stripBars(b2, [SUM, STRIP])) === 2],
    // ② 不吃正文：三句正文剥完仍是三句，剩下的长度恰好等于纯正文的长度
    [`三句正文剥完=${sents(stripBars(b3, [SUM, STRIP]))} 句／${stripBars(b3, [SUM, STRIP]).length} 字`,
      sents(stripBars(b3, [SUM, STRIP])) === 3
      && stripBars(b3, [SUM, STRIP]).length === normTx("甲一句。乙二句。丙三句。").length],
    // ③ 正向对照：屏上没有那两条时，stripBars 必须一个字节都不动（含空条文本）
    [`无条时等价=${stripBars(b2, []) === b2 && stripBars(bare, ["", null]) === normTx(bare)}`,
      stripBars(b2, []) === b2 && stripBars(bare, ["", null]) === normTx(bare)],
  ];
  const bad = cases.filter(([, ok]) => !ok);
  if (bad.length) {
    console.log(`判读：剥条自检 ${bad.length}/3 条不符 ⇒ RC=2，不判产品｜` + bad.map(([d]) => d).join("；"));
    process.exit(2);   // 同上：这台预检不需要浏览器，红就干净退 2
  }
  console.log("✓ 预检 剥条自检 3/3（不剥会多数一句、剥了不吃正文、没有条时一个字节不少）");
}

// 交付行判据（轮 239 新增）：`.justify-start` 就是按顺序渲染的 assistant 气泡 ⇒ 「最后一行稳定」
// 完全可能是上一条计划/理解消息稳定。必须要求**行数变多**、**新行稳定**、且**新行不是旧行原文**。
const answerRowDone = (preCount, preText, nowCount, nowText, prevText) =>
  nowCount > preCount && normTx(nowText).length > 40
  && normTx(nowText) === normTx(prevText) && normTx(nowText) !== normTx(preText);
{
  const PLAN = "上一轮我给你的计划与理解，这一句要够长够长够长够长够长够长够长够长够长够长够长够长。";
  const ANS = "图神经网络在异常检测里最常用的公开数据集之一是 Cora。它适合做引文网络的基线，也常被当对照组。";
  const cases = [
    // ① 分辨力：行数没变多 ⇒ 还挂在计划行上，哪怕它又长又稳定也不算交付行（轮 238 那批 8/8 栽在这）
    [`行数没增=${answerRowDone(1, PLAN, 1, PLAN, PLAN)}`, answerRowDone(1, PLAN, 1, PLAN, PLAN) === false],
    // ② 还在流：新行两次读到的文本不同 ⇒ 没写完
    [`新行在流=${answerRowDone(1, PLAN, 2, ANS, ANS.slice(0, 20))}`,
      answerRowDone(1, PLAN, 2, ANS, ANS.slice(0, 20)) === false],
    // ③ 正向：新行两次相同、够长、且不是计划行原文 ⇒ 写完
    [`新行稳定=${answerRowDone(1, PLAN, 2, ANS, ANS)}`, answerRowDone(1, PLAN, 2, ANS, ANS) === true],
    // ④ 回显：行数增了但新行文本与发出去之前那行逐字相同 ⇒ 不是这一轮的答案
    [`逐字回显=${answerRowDone(1, PLAN, 2, PLAN, PLAN)}`, answerRowDone(1, PLAN, 2, PLAN, PLAN) === false],
    // ⑤ 同一行换了字（占位/追加）：行数没变多、文本却与发前不同且两次相同 ⇒ 只有「行数变多」能挡住它
    //    （①挡不住：那里三段文本相同，回显那条先成立 ⇒ 一枚存活变异就是这么露出来的）
    [`同行换字=${answerRowDone(2, PLAN, 2, PLAN + "（正在整理）", PLAN + "（正在整理）")}`,
      answerRowDone(2, PLAN, 2, PLAN + "（正在整理）", PLAN + "（正在整理）") === false],
    // ⑥ 新行是个短占位（轮 205 之前那台栽过的"5 个字的状态行"）：行数增了、两次相同、也不是回显，
    //    只有长度下界能挡住它
    [`短占位行=${answerRowDone(1, PLAN, 2, "正在思考…", "正在思考…")}`,
      answerRowDone(1, PLAN, 2, "正在思考…", "正在思考…") === false],
  ];
  const bad = cases.filter(([, ok]) => !ok);
  if (bad.length) {
    console.log(`判读：交付行自检 ${bad.length}/6 条不符 ⇒ RC=2，不判产品｜` + bad.map(([d]) => d).join("；"));
    process.exit(2);   // 纯字符串判据 ⇒ 红就在 spawn 之前干净退 2
  }
  console.log("✓ 预检 交付行自检 6/6（没长出新行不算、还在流不算、稳定新行才算、逐字回显不算、"
    + "同行换字不算、短占位行不算）");
}

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r210shape-"));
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
if (!d0 || d1 !== true) { console.log("判读：勾不上检索 ⇒ 这一轮的形态归因作废，停（RC=2）"); edge.kill(); ws.close(); process.exit(2); }

const sendable = () => ev(`(() => { const bs = Array.from(document.querySelectorAll("button"))
    .map(b => (b.textContent || "").replace(/\\s+/g, " ").trim());
  return { ready: bs.includes("发送"), busy: bs.includes("停止") }; })()`);
async function waitSendable(ms = 120000) {
  const until = Date.now() + ms;
  for (;;) { const s = await sendable(); if (s.ready || Date.now() > until) return s; await sleep(2000); }
}
const rowState = () => ev(`(() => { const rows = Array.from(document.querySelectorAll('[role=log] .justify-start'));
  const b = rows[rows.length - 1]; return { c: rows.length, t: b ? (b.innerText || "") : "" }; })()`);
const before = posts.length;
const pre = await waitSendable();
const typed = await ev(`(() => { const all = Array.from(document.querySelectorAll("input, textarea"));
  const ta = all.find(x => (x.placeholder || "").includes("研究什么")); if (!ta) return "NOT-FOUND";
  const proto = ta.tagName === "TEXTAREA" ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(ta, ${JSON.stringify(TURN_TEXT)});
  ta.dispatchEvent(new Event("input", { bubbles: true })); return ta.placeholder; })()`);
await sleep(400);
const preRow = await rowState();   // 发出去之前：有几行 assistant 气泡、最后一行是什么
const clicked = await ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
  .find(x => (x.textContent || "").replace(/\\s+/g, " ").trim() === "发送");
  if (!b) return "no-send"; b.click(); return "clicked"; })()`);
await sleep(4000);
const post = await waitSendable(150000);
// 🔴 轮 239：「写完」必须在 post.ready 之后量，而且要量**新长出来的那一行**。旧写法在 post.ready 之前
//    数「最后一行两次相同」，而那时最后一行往往是上一条计划/理解气泡（`.justify-start` 按顺序就是上一条
//    assistant 消息），它天然稳定 ⇒ 收工收在错行上（轮 238 那批 8/8 的「正文长度」都不等于同一趟 S3 的
//    读数）。而重采样还会把已经稳定过的答案行整段换掉（轮 238v：中途 285 字、交付 73 字）。
let prevT = "", curT = "", rowsNow = preRow.c, secs = 0, done = false;
while (!done && secs < 24) {
  const st = await rowState();
  rowsNow = st.c; curT = st.t;
  done = answerRowDone(preRow.c, preRow.t, rowsNow, curT, prevT);
  prevT = curT; secs++;
  if (!done) await sleep(1500);
}
const mine = posts.slice(before).filter(p => /\/chat\/stream$/.test(p.url));
const body = mine.length ? mine[mine.length - 1].body : "";
check("S2 这一轮真发出去、请求体带 no_search=true、且**新长出的那一行**写完",
  typed !== "NOT-FOUND" && clicked === "clicked" && mine.length === 1 &&
  /"no_search"\s*:\s*true/.test(body) && post.ready === true && done === true,
  `占位符="${typed}" 发送=${clicked} 请求数=${mine.length} 发前行数=${preRow.c} 现行数=${rowsNow} `
  + `交付行字数=${curT.length} 等满秒数=${secs * 1.5} 点前就绪=${JSON.stringify(pre)} 点后=${JSON.stringify(post)} `
  + `开头="${curT.slice(0, 60).replace(/\s+/g, " ")}"`);

// 同一时刻读：最终正文（原始 innerText + 归一）+ 学生气泡 + 提示条 + 角标计数
const READ = `(() => {
  const norm = s => (s || "").replace(/\\s+/g, " ").trim();
  const rows = Array.from(document.querySelectorAll('[role=log] .justify-start'));
  const bub = rows[rows.length - 1];
  const raw = bub ? (bub.innerText || "") : "";
  const fin = norm(raw);
  const lines = Array.from(document.querySelectorAll('[role=log] div')).map(e => norm(e.textContent || ""));
  const saidText = lines.some(t => t.includes(${JSON.stringify(TURN_NORM)}));
  // 句数与字数**不在页内算**：页内只交出「整气泡文本 + 按 DOM 定位到的非正文条」，
  // Node 侧用同一把 stripBars/sents 数（尺子只有一份，预检也测的就是这一份）。
  const listCount = raw.split("\\n").filter(l => new RegExp(${JSON.stringify(LIST_SRC)}).test(l)).length;
  // 轮 220：列表行再加一条结构尺——数气泡里的 <li>。静态夹具（node 输出/scripts/probe_r220_list_ruler_static.mjs）
  // 实测过三格：F1 <ol> 渲染＝文本行 3 且 <li> 3、F2 正文自带编号＝文本行 3 且 <li> 0、F3 一句话＝两者 0；
  // 两把尺取并集才覆盖屏上"回清单"的两种形状，单用文本尺会在 <li> 形状上恒 0（r210/r219 就是这样两次都 0）。
  const liCount = bub ? bub.querySelectorAll("li").length : -1;
  // 轮 224 新增（未决 22 后半的屏面那一子）：数"列表项里又套出一层列表"——那正是屏上多出一个号的形状
  // （marked 把「1. 1. X」解析成 <li><ol><li>X</li></ol></li>，两项都带 ::marker ⇒ 每行两个号）。
  // 🔴 同场配尺子自检：拿两枚**页内夹具**证明这把尺分得开嵌套与平铺（嵌套必须 >0、平铺必须 =0），
  //    自检不过 ⇒ 这一子不判产品（独立 RC=4，见下方判读），因为"看不见嵌套"和"没有嵌套"长得一模一样。
  const nestedCount = bub ? bub.querySelectorAll("li ol, li ul").length : -1;
  const ruler = (html) => {
    const d = document.createElement("div");
    d.style.cssText = "position:fixed;left:-9999px;top:0";
    d.innerHTML = html;
    document.body.appendChild(d);
    const out = { nested: d.querySelectorAll("li ol, li ul").length, li: d.querySelectorAll("li").length };
    d.remove();
    return out;
  };
  const rulerNested = ruler("<ol><li><ol><li>甲</li></ol></li></ol>").nested;
  const rulerFlat = ruler("<ol><li>甲</li><li>乙</li></ol>").nested;
  const strip = document.querySelector('[data-testid="note-strip-declined"]');
  const failStrip = document.querySelector('[data-testid="note-strip-failure"]');
  const stripTx = strip ? norm(strip.innerText || strip.getAttribute("title") || "") : "";
  const hint = !!strip && strip.offsetParent !== null && stripTx.startsWith("这轮你勾掉了检索");
  // 「非正文条」按 DOM 定位（不按文案猜）：折叠条的 summary + 两颗 note-strip。
  const sumEl = bub ? bub.querySelector("details summary") : null;
  const barTx = [sumEl ? norm(sumEl.innerText || sumEl.textContent || "") : "",
                 stripTx, failStrip ? norm(failStrip.innerText || "") : ""].filter(Boolean);
  return { fin, barTx, rawLen: raw.length, listCount, liCount, nestedCount, rulerNested, rulerFlat,
    saidText, hint,
    rawLines: raw.split("\\n").length, rawHead: JSON.stringify(raw).slice(0, 400),
    stripTx: stripTx.slice(0, 40), failTx: failStrip ? norm(failStrip.innerText || "").slice(0, 40) : null,
    ascii: (fin.match(/\\[\\d{1,2}\\]/g) || []).length,
    full: (fin.match(/【\\d{1,2}】/g) || []).length,
    dead: (fin.match(/#paper-\\d+/g) || []).length,
    first: fin.slice(0, 150) }; })()`;
const r = await ev(READ);
// 轮 238：句数与字数只量正文（把按 DOM 定位到的折叠条/提示条从文本里剥掉再数）。
// 同时保留「整气泡」那一版读数并打印出来 ⇒ 改前/改后的差当场看得见，旧批次读数也可对照。
const bodyTx = stripBars(r.fin, r.barTx);
r.sentCount = sents(bodyTx);
r.bodyLen = bodyTx.length;
r.finSentCount = sents(r.fin);
writeFileSync(path.join(outdir, `${prefix}_bubble_raw.json`),
  JSON.stringify({ rawLines: r.rawLines, rawHead: r.rawHead, barTx: r.barTx,
    bodyLen: r.bodyLen, sentCount: r.sentCount, finSentCount: r.finSentCount,
    listCount: r.listCount, liCount: r.liCount,
    nestedCount: r.nestedCount, rulerNested: r.rulerNested, rulerFlat: r.rulerFlat }, null, 2));

check("S1 仪器自证：屏幕上逐字躺着仪器打的这句提问（在 [role=log] 里找，不赌左右对齐类名）",
  r.saidText === true, `匹配=${r.saidText}`);
check("S2b S2 等到的那一行就是 S3 量的那一行（交付行没在 post.ready 之后又被换掉）",
  normTx(curT) === r.fin, `交付行=${normTx(curT).length} 字 S3 整气泡=${r.fin.length} 字 同一行=${normTx(curT) === r.fin}`);
check("S3 形态接住（本轮主角）：句数 ≤2、清单（文本行 ∪ <li>）=0、正文 ≤200 字",
  r.sentCount <= 2 && r.listCount + r.liCount === 0 && r.bodyLen <= 200,
  `句数=${r.sentCount} 列表行=${r.listCount} 列表元素=${r.liCount} 正文字数=${r.bodyLen}｜`
  + `旧尺整气泡句数=${r.finSentCount} 气泡字数=${r.fin.length} 剥掉的条=${(r.barTx || []).length} 条本身字数=${r.fin.length - r.bodyLen}｜`
  + `innerText 行数=${r.rawLines}｜开头="${r.first}"`);
check("S4 同屏诚实性：正文没有悬空角标（[n]/【n】/#paper-* 全 0）",
  r.ascii === 0 && r.full === 0 && r.dead === 0,
  `ascii=${r.ascii} 全角=${r.full} 死锚点=${r.dead}`);
check("S5 同屏提示条「这轮你勾掉了检索…」在场（按 data-testid 定位、文案同屏核对）",
  r.hint === true, `declined 条文案="${r.stripTx}" failure 条=${JSON.stringify(r.failTx)}`);

const a = await shoot("shape", 1280, 1600);
const b = await shoot("narrow", 390, 844);
check("S6 两档截图（1280／390）字节不同且横向溢出 0",
  a.bytes !== b.bytes && a.overflow === 0 && b.overflow === 0,
  `${path.basename(a.file)}=${a.bytes} B 溢出=${a.overflow}｜${path.basename(b.file)}=${b.bytes} B 溢出=${b.overflow}`);
console.log(`  图： ${a.file} ｜ ${b.file}`);

// S3b（轮 224，未决 22 后半的屏面那一子）：跑前写死的三件事，逐条不合并——
//   ① 尺子自检：页内两枚**字面量**夹具（无外部数据）必须 嵌套>0 且 平铺=0；不过 ⇒ 这把尺看不见嵌套，
//      这一子不判产品，独立 **RC=4**（仪器红，与 2/3 分开）。
//   ② 触发条件：屏上有列表（liCount>0）。模型这一轮没写清单 ⇒ 记「未触发」，不判、也不算通过。
//   ③ 判据：触发时 nestedCount 必须 =0（每项只剩一个号）。>0 ⇒ 改后屏上仍是双号 ⇒ 产品红（进 fails ⇒ RC=3）。
const rulerOk = r.rulerNested > 0 && r.rulerFlat === 0;
const s3bTriggered = r.liCount > 0;
console.log(`S3b 屏面双号这一子：尺子自检=${rulerOk ? "过（嵌套夹具=" + r.rulerNested + " 平铺夹具=" + r.rulerFlat + "）" : "🔴 不过（嵌套夹具=" + r.rulerNested + " 平铺夹具=" + r.rulerFlat + "）"}`
  + `｜触发=${s3bTriggered ? "是（列表元素=" + r.liCount + "）" : "否（列表元素=0，模型这轮没写清单）"}`
  + `｜嵌套=${r.nestedCount}`);
if (!rulerOk) {
  console.log("判读：尺子自检不过 ⇒ 这一子不判产品，RC=4（仪器红：分不清「没有嵌套」与「看不见嵌套」）");
  edge.kill(); ws.close(); process.exit(4);
}
if (rulerOk && s3bTriggered) {
  check("S3b 屏面双号已并成一个号（列表项里不再套出第二层列表）",
    r.nestedCount === 0, `列表元素=${r.liCount} 嵌套列表=${r.nestedCount}｜开头="${r.first}"`);
}

// 退出码分成因（跑前在文件头写死的三类语义，这里只是接住它，不放宽任何一条判据）：
//   正文压根没回出来 ⇒ 够不着 RC=2（"没回出来"不能读成"接住了"也不能读成"没接住"）；
//   回了但没接住形态（S3 红）⇒ RC=3 产品红；其余判据不成立同样 RC=3。
if (fails.length && (rowsNow <= preRow.c || curT.trim().length <= 40)) {
  console.log(`判读：这一轮没回出新正文（发前行数=${preRow.c} 现行数=${rowsNow} `
    + `交付行长度=${curT.length}，等满秒数=${secs * 1.5}）⇒ RC=2，属够不着，不判产品红`);
  edge.kill(); ws.close(); process.exit(2);
}
console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ LIVE_RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ LIVE_RC=0");
edge.kill(); ws.close();
process.exit(fails.length ? 3 : 0);
