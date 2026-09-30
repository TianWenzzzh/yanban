// 轮 185 B5 PDF 段落级定位：点角标之后，那一格必须写得出「第几页 · 哪一节」，写不出必须明说写不出。
//
// 用法：node 输出/scripts/ui_verify_r185_pdf.mjs --base http://127.0.0.1:8169 --port 9449 \
//         --outdir code/yanban/docs/screenshots --prefix r185
// 退出码：0 = 判据全绿且出图；2 = 连不上/没挂载；3 = 有判据不成立（读数作废，不报喜）
//
// 为什么页码要读两遍（DOM 一遍、后端 /cite/context 一遍）：这一格的价值全在"那个 3 是真的量出来的"。
// 只从 DOM 数，等于让被验的东西自己给自己作证。夹具里那句在 PDF 第 3 页，所以期望值 3 来自夹具设计，
// 与屏幕上的读数两条独立。
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8169";
const cdpPort = argv.port || "9449";
const outdir = argv.outdir || "code/yanban/docs/screenshots";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r185pdf-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1500", "about:blank"], { stdio: "ignore" });

let version = null;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); break; }
  catch { await sleep(500); }
}
if (!version) { console.log(`判读：连不上 CDP :${cdpPort} ⇒ RC=2`); edge.kill(); process.exit(2); }

const list = await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json();
const page = list.find(t => t.type === "page");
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
  console.log(`${ok ? "✓" : "🔴"} ${name}${detail ? `｜${detail}` : ""}`);
  if (!ok) fails.push(name);
};

async function shoot(name, w, h, scrollSel) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  if (scrollSel) {
    await ev(`(() => { const el = document.querySelector('${scrollSel}');
      if (el) el.scrollIntoView({ block: "center" }); return 1; })()`);
    await sleep(500);
  }
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${argv.prefix || "r185"}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
}

const COMPOSER = `input[placeholder^="说说你想研究"]`;
const CITE = `[data-testid^="cite-"]`;
// 依据卡里每一行片段单独读回来：一张卡最多两条片段，一条可能在 PDF 里、另一条只在摘要里。
// 🔴 首跑只取了"整张卡上第一个 cite-page / 第一个 cite-page-missing"，于是两条混成一谈——
//    负例那次其实同时有一行报了页（那句在 PDF 第 1 页里真有对应文字），判据看着过了却是巧合。
//    按行配对之后，"哪一行报了页、哪一行明说没定位到"才各是各的。
const readCard = () => ev(`(() => {
  const card = document.querySelector('${CITE}');
  const spans = card ? Array.from(card.querySelectorAll("mark")).map(m => {
    const row = m.closest("div");
    const p = row ? row.querySelector('[data-testid="cite-page"]') : null;
    const miss = row ? row.querySelector('[data-testid="cite-page-missing"]') : null;
    const src = row ? row.querySelector("span") : null;
    const flat = el => el ? el.innerText.replace(/\\s+/g, " ").trim() : "";
    return { mark: m.textContent || "", source: flat(src), page: flat(p), missing: flat(miss) };
  }) : [];
  const frame = document.querySelector('[data-testid="pdf-frame"]');
  const jump = card ? Array.from(card.querySelectorAll("button")).find(b => /看这页/.test(b.textContent)) : null;
  return { status: card ? card.getAttribute("data-testid") : null, spans,
    hasJump: !!jump, frameSrc: frame ? (frame.getAttribute("src") || "") : "",
    overflowX: document.documentElement.scrollWidth - window.innerWidth }; })()`);

const clickAnchor = which => ev(`(() => {
  const a = document.querySelectorAll('a[href^="#paper-"]');
  if (!a.length) return "none";
  const el = ${JSON.stringify(which)} === "last" ? a[a.length - 1] : a[0];
  el.click(); return a.length + ":" + (el.textContent || ""); })()`);

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }

await ev(`(() => { const i = document.querySelector('${COMPOSER}');
  const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
  d.set.call(i, "我们实验室在做光伏功率预测，我想找一个还没人做的点");
  i.dispatchEvent(new Event("input", { bubbles: true }));
  i.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); return 1; })()`);

let card = null;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  card = await readCard();
  if (card.spans.length) break;
}

const anchors = await clickAnchor("first");
check("回复里有可点的角标（正文引用真的渲染成了链接）", anchors !== "none", `角标=${anchors}`);
for (let i = 0; i < 12; i++) {
  await sleep(700);
  card = await readCard();
  if (card.status === "cite-grounded" && card.spans.some(s => /第 \d+ 页/.test(s.page))) break;
}
const located = card.spans.filter(s => /第 \d+ 页/.test(s.page));
check("点角标后依据卡是 grounded 态", card.status === "cite-grounded", `status=${card.status}`);
check("高亮那一格给的是原文片段（不是又一句解释）",
  card.spans.some(s => /three baselines/.test(s.mark)),
  `marks=${JSON.stringify(card.spans.map(s => s.mark.slice(0, 46)))}`);
check("依据卡写得出「第 3 页 · experiments」（夹具里那句就在第 3 页）",
  card.spans.some(s => /第 3 页/.test(s.page) && /experiments/.test(s.page)),
  `pages=${JSON.stringify(card.spans.map(s => s.page))}`);
check("有「看这页」这颗键", card.hasJump);
// 🔴 正向那张图必须**在这里**拍：后面还要点第二次角标（负例），那时屏幕上已是另一张卡。
//    首跑把 grounded 那张放在负例之后拍，两张图字节一模一样（125618 B）＝同一屏拍了两遍。
await shoot("pdf_grounded", 1280, 1500, CITE);

// 后端那一份读数：与 DOM 各读各的，两边必须说同一个页码。
// project_id 从产品自己拼的导出 URL 里读（面板的论文是 done 事件带进来的，页面没发过 /paper/{pid} 的 GET）
const pid = await ev(`(() => {
  const a = document.querySelector("a[download]"); if (!a) return "";
  return decodeURIComponent(new URL(a.getAttribute("href"), location.origin).pathname.split("/")[3] || ""); })()`);
check("从产品自己拼的导出 URL 里读到 project_id", !!pid && pid !== "paper", `pid=${pid}`);
const be = await ev(`(async () => {
  const r = await fetch("/companion/cite/context", { method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: ${JSON.stringify(pid)}, claim:
      "那篇比了 3 个 three baselines over two years of measured data on 96 sites [1]。",
      paper_index: 1, filename: "paper.pdf" }) });
  if (!r.ok) return { http: r.status, text: (await r.text()).slice(0, 120) };
  const j = await r.json();
  return { http: r.status, status: j.status,
    first: j.spans && j.spans[0] ? { found: j.spans[0].found, page: j.spans[0].page,
      section: j.spans[0].section, source: j.spans[0].source } : null }; })()`);
check("后端 /cite/context 也报第 3 页 · experiments（与屏幕那一份对上）",
  be.first && be.first.found === true && be.first.page === 3 && be.first.section === "experiments",
  JSON.stringify(be));

// 点「看这页」→ 抽屉里的 iframe 必须带着 #page=3
await ev(`(() => { const card = document.querySelector('${CITE}');
  const b = card && Array.from(card.querySelectorAll("button")).find(x => /看这页/.test(x.textContent));
  if (b) b.click(); return !!b; })()`);
let frameSrc = "";
for (let i = 0; i < 12; i++) {
  await sleep(900);
  frameSrc = (await readCard()).frameSrc;
  if (frameSrc.includes("#page=")) break;
}
check("「看这页」把第 3 页交给了抽屉的 PDF 视图（iframe src 带 #page=3）",
  /#page=3$/.test(frameSrc), `src=${frameSrc}`);
await shoot("pdf_drawer", 1280, 1500, null);

// 反向：只在摘要里出现的那句，整张卡都不许报页码，必须报"没定位到页"
await ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
  .find(x => /关闭/.test(x.textContent || "")); if (b) b.click(); return !!b; })()`);
await sleep(600);
await clickAnchor("last");
let neg = null;
for (let i = 0; i < 12; i++) {
  await sleep(700);
  neg = await readCard();
  if (neg.spans.some(s => s.missing || /第 \d+ 页/.test(s.page))) break;
}
check("只在摘要里的那句：整张卡都报「没定位到页」，没有一行硬给页码",
  neg.spans.length > 0 && neg.spans.every(s => s.missing) && located.length > 0,
  `spans=${JSON.stringify(neg.spans.map(s => ({ source: s.source, page: s.page, missing: !!s.missing })))}`);
await shoot("pdf_missing", 1280, 1500, CITE);

const wide = await readCard();
check("1280 档：依据卡可见且横向溢出 0", !!wide.status && wide.overflowX === 0,
  `overflowX=${wide.overflowX}`);
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await sleep(700);
const narrow = await readCard();
check("390 档：横向溢出 0（窄屏不强行摊开这一行）", narrow.overflowX === 0, `overflowX=${narrow.overflowX}`);

console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
edge.kill();
ws.close();
process.exit(fails.length ? 3 : 0);
