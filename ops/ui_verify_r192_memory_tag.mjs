// 轮 192 U9：记忆徽标（"这条是什么"）必须由后端那张表说话。
//
// 上一轮实测到的缺陷：MemoryPanel.tsx 自己写了 6 个键的 KIND_LABEL，而同一行下面的「出处」来自后端
// SOURCE_WHO —— 一行里两个口径；对话区「研伴这轮参考了 N 条记录」更是直接打 [user_note] 这种英文 kind。
// 现在三处都读 episodic_memory.source_tag()。
//
// 判据怎么才算不骗自己：
//  · 屏上每行徽标必须与 node 侧直接 HTTP 问后端拿到的那一行 `tag` 逐行相等（两边独立来源，对得上才算"来自后端"）；
//  · 再钉一条反向的：屏上任何一行的徽标都不许等于它的**原始英文 kind**（前端那张表删了之后，
//    等于 kind 只可能发生在"库里认不出这个 kind"的行上——所以这里只断言已知 kind 的那几行）。
//  · 召回那一行（对话区 details）同理：必须是中文标签，不是 `[user_note]`。
// 已知限制：夹具的 /_probe/tamper 只能改 detail_json，改不了 kind ⇒ "把库里 kind 换成认不出的值、
//  屏上应退回原始 kind"这一条本轮没在界面上量，由 tests2 的静态判据与后端用例覆盖。
//
// 用法：node 输出/scripts/ui_verify_r192_memory_tag.mjs --base http://127.0.0.1:8188 --port 9455 \
//         --outdir code/yanban/docs/screenshots --prefix r192
// 退出码：0 = 判据全绿且出图；2 = 连不上/没挂载；3 = 有判据不成立（读数作废，不报喜）
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8188";
const cdpPort = argv.port || "9455";
const outdir = argv.outdir || "code/yanban/docs/screenshots";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r192tag-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1600", "about:blank"], { stdio: "ignore" });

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
  if (scrollSel) await ev(`(() => { const el = document.querySelector('${scrollSel}');
    if (el) el.scrollIntoView({ block: "center" }); return 1; })()`);
  await sleep(500);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${argv.prefix || "r192"}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
}

const COMPOSER = `input[placeholder^="说说你想研究"]`;
// 一把读回：面板每行的徽标/正文/出处、对话区召回行、横向溢出
const READ = `(() => {
  const rows = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]')).map(el => {
    const row = el.closest('div.rounded-lg') || el.parentElement;
    const badge = row ? row.querySelector('span.rounded') : null;
    const id = /mem-source-(\\d+)$/.exec(el.getAttribute('data-testid') || '');
    return { id: id ? Number(id[1]) : null,
      badge: badge ? (badge.textContent || "").replace(/\\s+/g, " ").trim() : null,
      source: (el.textContent || "").replace(/\\s+/g, " ").trim(),
      visible: !!el.offsetParent };
  });
  const li = Array.from(document.querySelectorAll('[data-testid^="used-memory-"]')).map(el => ({
    testid: el.getAttribute("data-testid"),
    text: (el.textContent || "").replace(/\\s+/g, " ").trim() }));
  const sum = Array.from(document.querySelectorAll("summary")).find(s => /参考了/.test(s.textContent || ""));
  return { rows, li, summary: sum ? (sum.textContent || "").replace(/\\s+/g, " ").trim() : null,
    cards: document.querySelectorAll('[id^="paper-"]').length,
    overflowX: document.documentElement.scrollWidth - window.innerWidth }; })()`;

async function backend(pid) {
  const r = await fetch(`${base}/companion/memory/${pid}/all`);
  if (!r.ok) throw new Error(`后端 /memory/${pid}/all ⇒ ${r.status}`);
  const j = await r.json();
  return (j.memories || []).map(m => ({ id: m.id, kind: m.kind, tag: m.tag, source: m.source }));
}

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }

await ev(`window.prompt = () => "轮 192 取证：不需要这类方法"; 1`);
const typeAndSend = async text => {
  await ev(`(() => { const i = document.querySelector('${COMPOSER}');
    const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
    d.set.call(i, ${JSON.stringify(text)});
    i.dispatchEvent(new Event("input", { bubbles: true }));
    i.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); return 1; })()`);
};
await typeAndSend("我们实验室在做光伏功率预测，我想找一个还没人做的点");

let s = null;
for (let i = 0; i < 25; i++) { await sleep(800); s = await ev(READ); if (s.cards > 0) break; }
check("跑完一轮：桩检索的三篇入了库（有卡片才能造 paper_feedback）", s.cards === 3, `cards=${s.cards}`);

const pidInfo = await ev(`(() => {
  const e = performance.getEntriesByType("resource").map(x => x.name)
    .filter(n => /\\/companion\\/memory\\/[^/]+\\/all/.test(n));
  const m = e.length ? /\\/companion\\/memory\\/([^/]+)\\/all/.exec(e[0]) : null;
  return { pid: m ? decodeURIComponent(m[1]) : "", asked: e.length }; })()`);

// 面板里加一条显式笔记（写入走产品代码，不碰夹具）
const tabbed = await ev(`(() => { const b = Array.from(document.querySelectorAll("button,span,div"))
  .find(x => x.textContent === "记忆" && x.offsetParent !== null); if (!b) return "none"; b.click(); return "记忆"; })()`);
await sleep(900);
for (let i = 0; i < 6 && tabbed !== "none"; i++) {
  const noteBox = await ev(`(() => { const ins = Array.from(document.querySelectorAll("input"))
    .find(x => /导师只认|记住/.test(x.placeholder || "")); if (!ins) return 0;
    const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
    d.set.call(ins, "我导师只认中文核心期刊"); ins.dispatchEvent(new Event("input", { bubbles: true })); return 1; })()`);
  if (noteBox) break;
  await sleep(700);
}
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").trim() === "记住");
  if (b) b.click(); return 1; })()`);
await sleep(1200);
// 卡片上排掉一篇 → 库里多一条 paper_feedback
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").includes("不感兴趣"));
  if (b) b.click(); return 1; })()`);
await sleep(1200);
// 再问一句带上"数据集"，让检索想起那条笔记（召回那一行才有内容）
await typeAndSend("那按我导师的要求，数据集该用什么？");
for (let i = 0; i < 25; i++) { await sleep(800); s = await ev(READ); if (s.li.length > 0) break; }

const askNow = await ev(`(() => {
  const e = performance.getEntriesByType("resource").map(x => x.name)
    .filter(n => /\\/companion\\/memory\\/[^/]+\\/all/.test(n));
  const m = e.length ? /\\/companion\\/memory\\/([^/]+)\\/all/.exec(e[0]) : null;
  return { pid: m ? decodeURIComponent(m[1]) : "", asked: e.length }; })()`);
check("面板确实向后端要过记忆清单（不是本地拼的）", !!askNow.pid && askNow.asked >= 1,
  `pid=${askNow.pid} 次数=${askNow.asked}`);
// 清单只在挂载与「刷新」时读；最后那一轮又写了事件 ⇒ 不点刷新就是旧快照（产品有这颗按钮，仪器要用它）
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").trim() === "刷新");
  if (b) b.click(); return 1; })()`);
await sleep(1400);
const be = await backend(askNow.pid);
check("后端清单不为空（笔记+论文反馈至少两条）", be.length >= 2, `后端 ${be.length} 行`);

await sleep(1400);
s = await ev(READ);
const byId = new Map(be.map(r => [r.id, r]));
const paired = s.rows.filter(r => byId.has(r.id));
check("屏上行数 == 后端条数（没有藏行、也没有多行）", s.rows.length === be.length && paired.length === be.length,
  `屏=${s.rows.length} 后端=${be.length} 配对上=${paired.length}`);
const mismatched = paired.filter(r => r.badge !== byId.get(r.id).tag);
check("逐行对账：屏上徽标 == 后端 tag（无一行不符）", mismatched.length === 0,
  mismatched.slice(0, 3).map(r => `${r.id}:${r.badge}≠${byId.get(r.id).tag}`).join(" "));
const known = paired.filter(r => ["user_note", "paper_feedback", "state_change", "commitment",
  "intent_updated", "profile_learned", "assumption_feedback"].includes(byId.get(r.id).kind));
const leak = known.filter(r => r.badge === byId.get(r.id).kind);
check("已知 kind 的行：徽标不是英文原样（前端那张表确实没了）", known.length >= 2 && leak.length === 0,
  `已知行=${known.length} 露英文=${leak.length}`);
const noteRow = paired.find(r => byId.get(r.id).kind === "user_note");
check("笔记行的徽标是「你让我记住」且出处也写着谁写的",
  !!noteRow && noteRow.badge === "你让我记住" && noteRow.source.startsWith("出处：你显式让我记住"),
  noteRow ? `徽标=${noteRow.badge} 出处="${noteRow.source.slice(0, 30)}"` : "没读到 user_note 行");

await shoot("memory_tag_1280", 1280, 1600, '[data-testid^="mem-source-"]');

check("对话区那行说「参考了 N 条」并且逐条有 testid 锚点",
  !!s.summary && /参考了 \d+ 条/.test(s.summary) && s.li.length >= 1,
  `summary="${(s.summary || "").slice(0, 40)}" 条=${s.li.length}`);
// 🔴 首跑这里读到 4 条、图却与上一张逐字节相同：召回清单在 <details> 里，默认收起 ⇒
//    querySelectorAll 照样能拿到 DOM 文本，但"画面上看得见"这件事根本没被量。先点开再读。
await ev(`(() => { const sum = Array.from(document.querySelectorAll("summary"))
  .find(s => /参考了/.test(s.textContent || "")); if (sum) sum.click(); return 1; })()`);
await sleep(700);
const liShown = await ev(`(() => { const el = document.querySelector('[data-testid="used-memory-0"]');
  return el ? (el.offsetParent !== null ? 1 : 0) : -1; })()`);
check("召回那条清单展开后**真的在画面上**（offsetParent 非空，不是只在 DOM 里）", liShown === 1,
  `可见性=${liShown}`);
const firstL = s.li[0] ? s.li[0].text : "";
check("召回那一行用中文标签，不是 [user_note] 这种英文 kind",
  /^· \[.+?\]/.test(firstL) && !/\[[a-z_]+\]/.test(firstL), `首行="${firstL.slice(0, 40)}"`);
const recallTag = firstL.replace(/^· \[/, "").split("]")[0];
check("召回行的标签与后端同一张表给的一致",
  !!noteRow && recallTag === noteRow.badge, `召回="${recallTag}" 面板="${noteRow ? noteRow.badge : ""}"`);
await shoot("recall_tag_1280", 1280, 1600, '[data-testid="used-memory-0"]');

// 窄档：抽屉拉开后回到记忆页
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await sleep(700);
const drawer = await ev(`(() => { const b = Array.from(document.querySelectorAll("button"))
  .find(x => /论文·知识库|收起面板|记忆/.test((x.textContent || "").trim())); if (!b) return "none"; b.click(); return (b.textContent || "").trim(); })()`);
await sleep(800);
const n0 = await ev(READ);
check("390 档：徽标仍可见且横向溢出 0",
  drawer !== "none" && n0.rows.length >= 2 && n0.rows.every(r => r.visible) && n0.overflowX === 0,
  `抽屉="${drawer}" 行=${n0.rows.length} 溢出=${n0.overflowX}`);
await shoot("memory_tag_390", 390, 844, '[data-testid^="mem-source-"]');

console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
edge.kill(); ws.close();
process.exit(fails.length ? 3 : 0);
