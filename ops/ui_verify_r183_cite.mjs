// 轮 183 B2 点引用→看到支撑句：三态各自的呈现必须亲眼看得懂（CDP 无头 Edge）。
//
// 为什么不能只看 DOM 文本：这一条要判的是"true_gap 那一格会不会被读成有依据"、
// "接地片段有没有真的被高亮出来"——都是排版与措辞骗不骗人的问题。
// 用法：node 输出/scripts/ui_verify_r183_cite.mjs --base http://127.0.0.1:8164 --port 9442 \
//         --outdir code/yanban/docs/screenshots --prefix r183
// 退出码：0 = 判据全绿且出图；2 = 连不上/没挂载；3 = 有判据不成立（读数作废，不报喜）
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8164";
const cdpPort = argv.port || "9442";
const outdir = argv.outdir || "code/yanban/docs/screenshots";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r183cite-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1400", "about:blank"], { stdio: "ignore" });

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
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true });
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
  await sleep(700);
  await ev(`(() => { const el = document.querySelector('[data-testid^="cite-"]');
    if (el) el.scrollIntoView({ block: "center" }); return 1; })()`);
  await sleep(600);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${argv.prefix || "r183"}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
}

// 点正文里第 occ 颗指向 #paper-n 的角标（Markdown 渲成 <a href="#paper-n">）。
// 🔴 必须按"第几颗"点：一条回复里 [1] 出现两次（引对一句、编造一句），
//    只按编号点会永远点到第一颗，第二颗那一格根本没被验过。
const clickCite = (n, occ = 0) => ev(`(() => {
  const a = Array.from(document.querySelectorAll('a[href="#paper-${n}"]'));
  if (a.length <= ${occ}) return "none"; a[${occ}].click(); return a.length; })()`);

// 读那一格：块本身 + 它所在论文卡的标题 + 高亮片段 + 块内有没有"像依据的徽章"
const READ = `(() => {
  const el = document.querySelector('[data-testid^="cite-"]');
  if (!el) return null;
  const card = el.closest('[id^="paper-"]');
  const title = card ? (card.querySelector("div") || {}).textContent || "" : "";
  const mark = el.querySelector("mark");
  const r = mark ? mark.getBoundingClientRect() : null;
  return { testid: el.getAttribute("data-testid"),
    cardTitle: (title || "").trim().slice(0, 60),
    head: ((el.firstChild && el.firstChild.textContent) || "").trim(),
    markText: mark ? mark.textContent.trim() : "",
    markBg: mark ? getComputedStyle(mark).backgroundColor : "",
    markW: r ? Math.round(r.width) : 0,
    body: (el.innerText || "").replace(/\\s+/g, " ").slice(0, 240) }; })()`;

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }

await ev(`(() => {
  const ta = document.querySelector("textarea") || document.querySelector("input");
  const proto = ta.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(ta, "我们实验室在做光伏功率预测，我想找一个还没人做的点");
  ta.dispatchEvent(new Event("input", { bubbles: true })); return 1; })()`);
await sleep(200);
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return 1; })()`);
for (let i = 0; i < 30; i++) {
  await sleep(1000);
  const ready = await ev(`!!document.querySelector('a[href="#paper-1"]')`);
  if (ready) break;
}
check("回复里带着可点的角标", await ev(`document.querySelectorAll('a[href^="#paper-"]').length`) >= 2);

// ── 态一：引对了 ⇒ 高亮原文 ──
check("点第 1 个角标有反应", (await clickCite(1)) !== "none");
for (let i = 0; i < 10; i++) { if (await ev(`!!document.querySelector('[data-testid="cite-grounded"]')`)) break; await sleep(500); }
const g = await ev(READ);
console.log("  grounded 读数：", JSON.stringify(g));
check("接地态：标题句是「撑住上面那句话的原文」", !!g && g.head === "撑住上面那句话的原文", g && g.head);
check("接地态：片段被 <mark> 高亮（有底色、有宽度）",
  !!g && g.markText.length > 20 && g.markBg !== "rgba(0, 0, 0, 0)" && g.markW > 40,
  g && JSON.stringify({ bg: g.markBg, w: g.markW }));
check("接地态：高亮那句确实来自被点那篇的原文", !!g && /graph anomaly benchmarks/.test(g.markText), g && g.markText.slice(0, 60));
check("接地态：出现在正确那篇的卡里", !!g && /Contrastive URL/.test(g.cardTitle), g && g.cardTitle);
await shoot("cite_grounded", 1280, 1400);

// ── 读数：交付文本里还剩哪几颗角标（不判对错，只记下来）──
// 夹具的桩回复第 3 句原本挂 [2]，实测 repair 尾部的 renumber_citations 在交付前把它改指成 [1]，
// 所以 misnumbered 这一态在 live 路径拿不到截图（只在 tests2/test_cite_three_states.py 的用例层钉住）。
console.log("  交付角标 hrefs：", await ev(`JSON.stringify(Array.from(document.querySelectorAll('a[href^="#paper-"]')).map(a=>a.getAttribute("href")))`));

// ── 态二：整池都没有 ⇒ 直说没有依据，且不许有看起来像依据的徽章 ──
// 第三颗 [1] 长在"厨房配方"那句上：按编号点会点回第一句，所以这里必须按"第几颗"点。
check("点第三颗角标有反应", (await clickCite(1, 2)) !== "none");
for (let i = 0; i < 10; i++) { if (await ev(`!!document.querySelector('[data-testid="cite-true_gap"]')`)) break; await sleep(500); }
const t = await ev(READ);
console.log("  true_gap 读数：", JSON.stringify(t));
check("缺依据态：标题句是「这句目前没有文献支撑」", !!t && t.head === "这句目前没有文献支撑", t && t.head);
check("缺依据态：没有 <mark> 高亮片段（没依据就不许摆一段像依据的话）", !!t && t.markText === "", t && JSON.stringify({ mark: t.markText.slice(0, 30) }));
check("缺依据态：正文把「不要当作有出处的话转述」说出来", !!t && /不要当作有出处的话/.test(t.body), t && t.body.slice(0, 120));
await shoot("cite_gap", 1280, 1400);

// 窄屏：三态那一格不许横向溢出。
// 🔴 必须**在窄屏下重新点一次**：宽屏时右栏是常驻栏、panelOpen 仍是 false，
//    只把视口缩到 390 会让整块面板藏进未打开的抽屉里，量到的是"面板没开"而不是"这一格撑破视口"。
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 900, deviceScaleFactor: 1, mobile: false });
await sleep(700);
await clickCite(1, 2);
for (let i = 0; i < 10; i++) { if (await ev(`!!document.querySelector('[data-testid="cite-true_gap"]')`)) break; await sleep(500); }
const narrow = await ev(`(() => { const el = document.querySelector('[data-testid^="cite-"]');
  const de = document.documentElement; const r = el.getBoundingClientRect();
  return { vis: el.offsetParent !== null, w: Math.round(r.width), vw: window.innerWidth,
           overflowX: de.scrollWidth - window.innerWidth }; })()`);
check("390：重新点角标后那一格可见、不撑破视口、页面零横向溢出",
  narrow.vis && narrow.w <= narrow.vw && narrow.overflowX <= 0, JSON.stringify(narrow));
await shoot("cite_gap_390", 390, 900);

edge.kill();
if (fails.length) {
  console.log(`判读：${fails.length} 条判据不成立 ⇒ 读数作废（RC=3）：${fails.join("；")}`);
  process.exit(3);
}
console.log("判读：全部判据成立，图已落 docs/screenshots（RC=0）");
