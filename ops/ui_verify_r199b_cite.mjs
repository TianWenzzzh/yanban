// 轮 198b：把轮 183 的「点角标 → 看到支撑句」三态呈现重新跑一次目视取证并落盘。
//
// 为什么要重写仪器（不是重跑旧的）：旧版 ui_verify_r183_cite.mjs 本次复跑读数全红、
// 交付角标 hrefs=[]，诊断出它把字打进了 `document.querySelector("input")` 命中的**第一个**输入框
// （那枚占位符是 "说说你想研究什么…" 的 composer 在今天不是第一个 input）⇒ 根本没发出消息。
// 那是仪器漂移，不是产品回归。本版按 r195/r199 那套已证明能驱动本版的写法重写。
//
// 判据（跑前写死，跑完只改仪器不改判据）：
//  C0 前置：右面板里论文卡 ≥2 张（[id^="paper-"]）——否则"跳进空面板"也算 grounded 通过。
//  C1 回复里交付 ≥3 颗可点角标，且能按**前文内容**定位到"编造那句"（含 xylophone 的那颗）。
//     ——0 颗时打印诊断（composer 在不在、页面上所有 input 的占位符、最后一条助手消息前 160 字），
//       让"仪器没驱动起来"与"产品没给角标"两种成因分得开。
//  C2 正向对照：点"引对了那句"的角标 ⇒ 恰好 1 格 cite-*，testid=cite-grounded，
//     标题句逐字「撑住上面那句话的原文」，且那一格在 paper-1 卡里（卡标题含 Contrastive URL）。
//  C3 接地态：有 <mark>、底色不透明、宽度>40、文本含 graph anomaly benchmarks（图里看得见的原文）。
//  C4 页码不许作假：cite-page 与 cite-page-missing 恰好一个在场（B5 的"定位不到就明说"）。
//  C5 true_gap：点"编造那句"的角标 ⇒ 标题句逐字「这句目前没有文献支撑」、**没有** <mark>、
//     正文含后端 /cite/context 那句「不要当作有出处的话转述」（证明文案由后端驱动，不是前端写死）。
//  C6 三态互斥：任一时刻 [data-testid^="cite-"] 命中数恰好 1（不许 grounded 与 gap 同屏各摆一格）。
//  C7 1280 档：那一格可见、宽度 ≤ 视口、documentElement 横向溢出 0 → 图 grounded_1280。
//  C8 390 档：**在窄屏下重新点一次**后那一格仍可见、不撑破、溢出 0 → 图 gap_390。
//  C9 两张图字节数不同（同一画面重拍两张不算两个证据）。
//  观察（不判绿红）：交付角标的 href 清单——misnumbered 这一态在 live 路径会被 renumber_citations
//     在交付前改指，拿不到截图，只在 tests2/test_cite_three_states.py 用例层钉住。
//
// 用法：bash 输出/_scratch/run_r199b_cite.sh   （自带空闲端口守卫与按 LISTENING 行取 PID 收尾）
//      或手工：node 输出/scripts/ui_verify_r199b_cite.mjs --base http://127.0.0.1:<port> --port <cdp> \
//              --outdir code/yanban/docs/screenshots --prefix r199b
// 退出码：0 全绿｜2 连不上/没挂载｜3 有判据不成立（读数作废，不报喜）
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base;
const cdpPort = argv.port;
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r199b";
if (!base || !cdpPort) { console.log("判读：必须给 --base 与 --port ⇒ RC=2"); process.exit(2); }

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r199bcite-"));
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
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 300));
  return r.result.value;
};

const fails = [];
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "✓" : "✗"} ${name}${detail ? "｜" + detail : ""}`);
  if (!ok) fails.push(name);
};

// 每一格 cite-* 的完整读数：块本身 + 块内 <mark> + 页码那格的两种形态 + 它属于哪张论文卡。
// 🔴 选择器必须枚举三个 status，不能用 [data-testid^="cite-"]：块内还嵌着
//    data-testid="cite-page" / "cite-page-missing"（Companion.tsx:1310/1315），
//    前缀匹配会把它们也数成"格"，"同屏只有一格"这条判据就会假红。
const SEL = '[data-testid="cite-grounded"],[data-testid="cite-misnumbered"],[data-testid="cite-true_gap"]';
const CELLS = `(() => {
  const els = Array.from(document.querySelectorAll(${JSON.stringify(SEL)}));
  return els.map(el => {
    const card = el.closest('[id^="paper-"]');
    const mark = el.querySelector("mark");
    const r = mark ? mark.getBoundingClientRect() : null;
    const rr = el.getBoundingClientRect();
    return { testid: el.getAttribute("data-testid"),
      cardId: card ? card.id : "",
      cardTitle: card ? (((card.querySelector("div") || {}).textContent) || "").trim().slice(0, 60) : "",
      head: ((el.firstChild && el.firstChild.textContent) || "").trim(),
      markText: mark ? mark.textContent.trim() : "",
      markBg: mark ? getComputedStyle(mark).backgroundColor : "",
      markW: r ? Math.round(r.width) : 0,
      page: !!el.querySelector('[data-testid="cite-page"]'),
      pageMissing: !!el.querySelector('[data-testid="cite-page-missing"]'),
      vis: el.offsetParent !== null, width: Math.round(rr.width),
      body: (el.innerText || "").replace(/\\s+/g, " ").slice(0, 260) };
  }); })()`;

// 角标清单：href + 它前面那段文字（sentenceOfAnchor 的口径就是"角标所在那句"，
// 前文含 xylophone 的那颗就是"整池都没有依据"那句，含 SOTA recall 的那颗是引对的那句）。
// 🔴 按内容定位而不是按第几颗：renumber 之后三颗 href 可能全是 #paper-1，
//    硬编码下标一旦交付文本形状变了就会点到错的句子上（旧仪器就是这么假红的）。
const MARKS = `Array.from(document.querySelectorAll('a[href^="#paper-"]')).map((a, i) => ({
  i, href: a.getAttribute("href"),
  before: ((a.previousSibling && a.previousSibling.nodeValue) || "").replace(/\\s+/g, " ").slice(-64) }))`;

const clickMark = i => ev(`(() => { const a = document.querySelectorAll('a[href^="#paper-"]')[${i}];
  if (!a) return "none"; a.click(); return a.getAttribute("href"); })()`);

const CARDS = `(() => {
  const c = Array.from(document.querySelectorAll('[id^="paper-"]'));
  return { n: c.length, ids: c.map(x => x.id),
    titles: c.map(x => (((x.querySelector("div") || {}).textContent) || "").trim().slice(0, 44)) }; })()`;

async function shoot(tag, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  await ev(`(() => { const el = document.querySelector(${JSON.stringify(SEL)});
    if (el) el.scrollIntoView({ block: "center" }); return 1; })()`);
  await sleep(500);
  const r = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const f = path.join(outdir, `${prefix}_${tag}.png`);
  writeFileSync(f, Buffer.from(r.data, "base64"));
  return { file: f, bytes: statSync(f).size };
}

await send("Page.enable"); await send("Runtime.enable");
await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span,p,h1,h2,h3"))
    .find(d => (d.textContent || "").trim() === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：对话页没挂载 ⇒ RC=2"); edge.kill(); ws.close(); process.exit(2); }

const typed = await ev(`(() => { const ta = document.querySelector('input[placeholder="说说你想研究什么…"]');
  if (!ta) return 'no-composer';
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(ta,
    '我们实验室在做光伏功率预测，我想找一个还没人做的点');
  ta.dispatchEvent(new Event('input', { bubbles: true })); return 'typed'; })()`);
if (typed !== "typed") {
  console.log(`判读：composer 没打上进去（${typed}）⇒ RC=2`);
  edge.kill(); ws.close(); process.exit(2);
}
await sleep(300);   // 发送按钮 disabled={!input.trim()}：要等 React 把这次 state 画出来
const sent = await ev(`(() => { const b = Array.from(document.querySelectorAll('button'))
  .find(x => (x.textContent || '').trim() === '发送');
  if (!b) return 'no-send-button'; if (b.disabled) return 'send-disabled';
  b.click(); return 'clicked'; })()`);
if (sent !== "clicked") {
  console.log(`判读：发送没成功（${sent}）⇒ RC=2`);
  edge.kill(); ws.close(); process.exit(2);
}

let marks = [];
for (let i = 0; i < 40; i++) {
  await sleep(1000);
  marks = await ev(MARKS);
  if (marks.length >= 3) break;
}

// 诊断：0/少角标时把"仪器为什么没驱动起来"的线索全打出来（不猜，读屏）
if (marks.length < 3) {
  const diag = await ev(`(() => {
    const bubbles = Array.from(document.querySelectorAll('[data-role], .whitespace-pre-wrap, p'));
    const last = bubbles[bubbles.length - 1];
    return { composer: !!document.querySelector('input[placeholder="说说你想研究什么…"]'),
      inputs: Array.from(document.querySelectorAll("input,textarea")).slice(0, 8)
        .map(e => e.tagName + ':' + (e.placeholder || e.type || '')),
      lastBubble: last ? (last.innerText || '').replace(/\\s+/g, ' ').slice(0, 160) : '',
      cards: Array.from(document.querySelectorAll('[id^="paper-"]')).map(x => x.id) }; })()`);
  console.log("  诊断（角标不足 3 颗时）:", JSON.stringify(diag));
}
const cards = await ev(CARDS);
check("C0 右面板真有论文卡（≥2 张，夹具那两篇进来了）",
  cards.n >= 2, JSON.stringify(cards));
const gapMark = marks.find(m => /xylophone|厨房配方/.test(m.before));
const goodMark = marks.find(m => /SOTA|recall|benchmarks/.test(m.before));
check("C1 交付 ≥3 颗可点角标，且能按前文定位到「引对那句」与「编造那句」",
  marks.length >= 3 && !!goodMark && !!gapMark,
  `颗数=${marks.length} 引对=${goodMark ? goodMark.href + "#" + goodMark.i : "没找到"} 编造=${gapMark ? gapMark.href + "#" + gapMark.i : "没找到"}`);
console.log("  观察（交付角标 hrefs）:", JSON.stringify(marks.map(m => m.href)));

// ── C2/C3/C4：grounded ──
check("C2a 点「引对那句」的角标有反应", (await clickMark(goodMark ? goodMark.i : 0)) !== "none");
let cells = [];
for (let i = 0; i < 12; i++) {
  await sleep(500);
  cells = await ev(CELLS);
  if (cells.some(c => c.testid === "cite-grounded")) break;
}
const g = cells.find(c => c.testid === "cite-grounded") || cells[0];
check("C2 接地态：恰好 1 格 cite-*、testid=cite-grounded、标题句逐字「撑住上面那句话的原文」、在 paper-1 卡里",
  cells.length === 1 && !!g && g.testid === "cite-grounded"
  && g.head === "撑住上面那句话的原文" && g.cardId === "paper-1" && /Contrastive URL/.test(g.cardTitle),
  cells.length === 1 ? (g ? `${g.testid}｜head=${g.head}｜卡=${g.cardId}/${g.cardTitle}` : "没读数")
    : `同屏 ${cells.length} 格：${cells.map(c => c.testid).join(",")}`);
check("C3 接地态：<mark> 有底色有宽度，且那句逐字来自被点那篇的原文",
  !!g && g.markText.length > 20 && g.markBg !== "rgba(0, 0, 0, 0)" && g.markW > 40
  && /graph anomaly benchmarks/.test(g.markText),
  g ? JSON.stringify({ bg: g.markBg, w: g.markW, text: g.markText.slice(0, 52) }) : "无格");
check("C4 页码不许作假：cite-page 与 cite-page-missing 恰好一个在场",
  !!g && (g.page !== g.pageMissing), g ? JSON.stringify({ page: g.page, missing: g.pageMissing }) : "无格");
const shot1 = await shoot("cite_grounded_1280", 1280, 1600);
check("C7 1280 档：那一格可见、宽度不超视口、页面横向溢出 0",
  !!g && g.vis === true && g.width <= 1280 && (await ev(
    `document.documentElement.scrollWidth - document.documentElement.clientWidth`)) === 0,
  g ? `vis=${g.vis} w=${g.width}` : "无格");

// ── C5/C6：true_gap（必须换一颗角标点，且这一格不许再摆 <mark>）──
check("C5a 点「编造那句」的角标有反应", (await clickMark(gapMark ? gapMark.i : marks.length - 1)) !== "none");
for (let i = 0; i < 12; i++) {
  await sleep(500);
  cells = await ev(CELLS);
  if (cells.some(c => c.testid === "cite-true_gap")) break;
}
const t = cells.find(c => c.testid === "cite-true_gap") || cells[0];
check("C6 三态互斥：切换之后同屏仍然只有 1 格 cite-*",
  cells.length === 1, `同屏 ${cells.length} 格：${cells.map(c => c.testid).join(",")}`);
check("C5 缺依据态：testid=cite-true_gap、标题句逐字「这句目前没有文献支撑」、没有 <mark>、" +
  "正文含后端那句「不要当作有出处的话转述」",
  !!t && t.testid === "cite-true_gap" && t.head === "这句目前没有文献支撑" && t.markText === ""
  && /不要当作有出处的话/.test(t.body),
  t ? JSON.stringify({ testid: t.testid, head: t.head, mark: t.markText.slice(0, 20),
    body: t.body.slice(0, 90) }) : "没读数");

// ── C8：窄屏必须重新点一次，否则量到的是"抽屉没开"而不是"这一格撑破视口"──
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await sleep(700);
await clickMark(gapMark ? gapMark.i : marks.length - 1);
for (let i = 0; i < 12; i++) {
  await sleep(500);
  cells = await ev(CELLS);
  if (cells.length) break;
}
const narrow = cells[0] || null;
const nxOverflow = await ev(`document.documentElement.scrollWidth - document.documentElement.clientWidth`);
check("C8 390 档：重新点角标后那一格仍可见、不撑破视口、页面横向溢出 0",
  !!narrow && narrow.vis === true && narrow.width <= 390 && nxOverflow === 0,
  narrow ? `vis=${narrow.vis} w=${narrow.width} vw=${await ev("window.innerWidth")} 溢出=${nxOverflow}`
    : "没读数");
const shot2 = await shoot("cite_gap_390", 390, 844);
check("C9 两张图是不同的画面（字节数不同）",
  shot1.bytes !== shot2.bytes, `${shot1.file}=${shot1.bytes} B｜${shot2.file}=${shot2.bytes} B`);

console.log("  图：", shot1.file, "｜", shot2.file);
console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
edge.kill(); ws.close();
process.exit(fails.length ? 3 : 0);
