// 轮 245 呈现面：四形态引用记号在**交付气泡里各自长成什么**，逐形态量「可见 / 可点 / 点了有没有依据面板」。
//
// 为什么要这支仪器：未决 32 写着合并形态 `[1, 2, 3]`「气泡里点不动」，那句的证据是读源码 pattern
// （`Companion.tsx:81` 的 linkifyCitations 只认 `\[(\d{1,2})\]`）⇒ 是〔推断〕不是〔实测〕。§0.8 规定
// 渲染给人看的东西必须亲眼看图，本仪器出两张图（1280 与 390），图没看过就不写结论。
//
// 预登记判据（跑之前写死，跑完不改口）
//   R1 交付气泡读得到（含负对照那句 ⇒ 交付版确经清洗链出过货）。
//   R2 尺子有牙（正对照）：`[1]` 这一颗的叶子必须有可点祖先、href 形如 `#paper-1`，且点之后
//      出现 `[data-testid^="cite-"]` 的依据面板。任一条不成立 ⇒ RC=3（"可点"这把尺现在没牙，
//      任何"这一型点不动"的结论都不许写）。
//   R3 负对照不许恒真：无标记那句（"不用等别人先发"）的叶子必须**没有**可点祖先。
//   R4 逐形态申报（不判对错，只读数）：`[1, 2, 3]`、`【2】`、《篇名》 三格各报
//      {命中文本节点数, 叶子标签, 可点, href, color, text-decoration, cursor}。
//   R5 全量 anchors 清单与交付气泡 innerText 落 `输出/_scratch/r245_marks_bubble.json` 供复核。
//   R6 两张图落 docs/screenshots 且字节 > 0（命名 r245_marks_1280 / _390，不覆盖旧图）。
//
// 用法：PYTHONUTF8=1 起 ui_mark_forms_server_r245.py 8197，再
//   node 输出/scripts/ui_verify_r245_mark_forms.mjs --base http://127.0.0.1:8197 --port 9652 \
//        --outdir code/yanban/docs/screenshots --prefix r245
// 退出码：0 = R1–R3 成立且四格读数与两图齐／3 = 尺子没牙或恒真（读数作废）／2 = 连不上、应用没挂载
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8197";
const cdpPort = argv.port || "9652";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r245";
const ROOT = "E:/AIC智能体迁移包";

const MARKS = [
  { key: "M1 单号 [1]", mark: "[1]", control: "pos" },
  { key: "M2 合并 [1, 2, 3]", mark: "[1, 2, 3]", control: "form" },
  { key: "M3 全角 【2】", mark: "【2】", control: "form" },
  { key: "M4 篇名《Contrastive URL classification》", mark: "《Contrastive URL classification》", control: "form" },
  { key: "M5 无标记纯文本", mark: "不用等别人先发", control: "neg" },
];

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r245marks-"));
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
const note = s => console.log(s);

async function shoot(name, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(800);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${prefix}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  check(`图落盘且字节 > 0：${name}`, bytes > 0, `${file}（${bytes} B）`);
  return file;
}

// 一颗标记在 DOM 里的形态：命中的文本节点数、最里层元素、它的可点祖先、以及人眼能看到的样式
const PROBE = mark => `(() => {
  const mark = ${JSON.stringify(mark)};
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const hits = []; let node;
  while ((node = w.nextNode())) { if (node.textContent.includes(mark)) hits.push(node); }
  const leaf = hits.length ? hits[0].parentElement : null;
  const link = leaf ? leaf.closest('a,button,[role="button"]') : null;
  const cs = link ? getComputedStyle(link) : (leaf ? getComputedStyle(leaf) : null);
  const rr = leaf ? leaf.getBoundingClientRect() : null;
  return { n: hits.length, leafTag: leaf ? leaf.tagName : null,
    clickable: !!link, tag: link ? link.tagName : null,
    href: link && link.getAttribute("href") ? link.getAttribute("href") : null,
    color: cs ? cs.color : null, deco: cs ? cs.textDecorationLine : null,
    cursor: cs ? cs.cursor : null,
    visible: !!rr && rr.width > 0 && rr.height > 0,
    bg: cs ? cs.backgroundColor : null }; })()`;

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：本地应用没挂载 ⇒ RC=2（不是产品坏，是夹具服务没起或 dist 没渲出来）"); edge.kill(); process.exit(2); }

// R0 前置自证（首跑 RC=2 之后加的；加的是**更严**的接线检查，不是放宽任何判据）：
// 这一页有**两个 <input>**，按 DOM 顺序 `querySelector("input")` 抓到的是别的框 ⇒ 发送按钮
// disabled={!input.trim()} 一直不翻 ⇒ 点了静默无事、整轮不发（首跑读数 输出/_logs/r245_mark_forms.log，
// 诊断 输出/_scratch/r245_dom_diag.log 与 _diag2.log：占位符「说说你想研究什么…」那个才是发送框）。
// 正解＝按「与『发送』按钮同容器（往上最多 5 层）」定位，并当场验两件事：
// 框里的值 == 要发的文本，且按钮 disabled 由 true 翻成 false。任一不成立 ⇒ RC=2（夹具没接上）。
const typed = await ev(`(() => {
  const TEXT = "我们实验室在做光伏功率预测，我想找一个还没人做的点";
  const btn = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (!btn) return { err: "没有发送按钮" };
  const wasDisabled = btn.disabled;
  let host = btn.parentElement, box = null;
  for (let up = 0; up < 5 && host && !box; up++, host = host.parentElement) box = host.querySelector("input,textarea");
  if (!box) return { err: "发送按钮附近 5 层内没有输入控件", wasDisabled };
  box.focus();
  const proto = box.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(box, TEXT);
  box.dispatchEvent(new Event("input", { bubbles: true }));
  return { tag: box.tagName, ph: box.placeholder || "", value: box.value, want: TEXT,
           wasDisabled, nowDisabled: btn.disabled }; })()`);
await sleep(250);
const wired = !!typed && !typed.err && typed.value === typed.want &&
  typed.wasDisabled === true && typed.nowDisabled === false;
check("R0 发送框接线（按容器定位；值写进去了、按钮由 disabled 翻成可用）", wired, JSON.stringify(typed));
if (!wired) {
  console.log("判读：R0 不过 ⇒ RC=2（交互通道没接上，后面读到的屏面形态都不是本轮要量的那一轮）");
  edge.kill(); process.exit(2);
}
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return !!b; })()`);

let anchors = 0;
for (let i = 0; i < 40; i++) {
  await sleep(1000);
  anchors = await ev(`document.querySelectorAll('a[href^="#paper-"]').length`);
  const busy = await ev(`!!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (anchors > 0 && !busy) break;
}

// R1 交付气泡读得到：先按负对照那句把交付行找出来（轮 239 的教训——最后一行可能是计划条）
const bubble = await ev(`(() => {
  const need = "不用等别人先发";
  const rows = Array.from(document.querySelectorAll(".justify-start"));
  const el = rows.find(r => (r.innerText || "").includes(need));
  if (!el) return null;
  return { n: rows.length, len: (el.innerText || "").length,
           text: (el.innerText || "").slice(0, 1400),
           marks: {"[1]": (el.innerText || "").includes("[1]"),
                   "[1, 2, 3]": (el.innerText || "").includes("[1, 2, 3]"),
                   "【2】": (el.innerText || "").includes("【2】"),
                   "《Contrastive URL classification》": (el.innerText || "").includes("《Contrastive URL classification》")},
           anchors: Array.from(el.querySelectorAll('a[href^="#paper-"]')).map(a => a.getAttribute("href")) }; })()`);
check("R1 交付气泡读得到（含负对照那句）", !!bubble && bubble.len >= 80,
  bubble ? `行数=${bubble.n}｜正文=${bubble.len} 字｜anchors=${JSON.stringify(bubble.anchors)}` : "没找到交付行");
if (!bubble) { console.log("判读：R1 不过 ⇒ RC=2（交付行没读到，后面的形态读数无从谈起）"); edge.kill(); process.exit(2); }

note(`  交付正文里四形态的字面存在：${JSON.stringify(bubble.marks)}`);

// R2 尺子有牙（正对照）：先量 [1]，再点它，看依据面板出不出
const pos = await ev(PROBE("[1]"));
check("R2a 正对照 `[1]` 的叶子有可点祖先（href 指向 #paper-1）",
  pos.clickable && pos.href === "#paper-1", JSON.stringify(pos));
await ev(`(() => { const a = document.querySelector('a[href="#paper-1"]'); if (a) a.click(); return 1; })()`);
let panel = null;
for (let i = 0; i < 12; i++) {
  panel = await ev(`(() => { const el = document.querySelector('[data-testid^="cite-"]');
    return el ? el.getAttribute("data-testid") : null; })()`);
  if (panel) break;
  await sleep(500);
}
check("R2b 点了正对照那颗之后出现依据面板（data-testid^=cite-）", !!panel, `panel=${panel}`);
if (!(pos.clickable && pos.href === "#paper-1" && panel)) {
  console.log("判读：R2 不成立 ⇒ RC=3——『可点』这把尺现在没牙，本轮任何『这一型点不动』都不许写");
  edge.kill(); process.exit(3);
}

// R3 负对照不许恒真
const neg = await ev(PROBE(MARKS[4].mark));
check("R3 负对照（无标记那句）没有可点祖先", neg.n > 0 && !neg.clickable, JSON.stringify(neg));
if (!neg.n) {
  console.log("判读：负对照那句一个字都没命中 ⇒ RC=2（夹具没接上，不是产品坏）");
  edge.kill(); process.exit(2);
}
if (neg.clickable) {
  console.log("判读：负对照也『可点』⇒ RC=3——这条判据恒真，形态读数全部作废");
  edge.kill(); process.exit(3);
}

// R4 逐形态申报（不判对错）
note("R4 逐形态在屏上的真实形态（可点=有 <a>/<button> 祖先；样式是人眼读得对的线索）：");
const forms = {};
for (const m of MARKS) {
  forms[m.key] = await ev(PROBE(m.mark));
  note(`  ${m.key}：${JSON.stringify(forms[m.key])}`);
}
const anchorsAll = await ev(`JSON.stringify(Array.from(document.querySelectorAll('a[href^="#paper-"]')).map(a => a.getAttribute("href")))`);
note(`  交付行全部可点锚：${anchorsAll}`);

writeFileSync(path.join(ROOT, "输出/_scratch/r245_marks_bubble.json"),
  JSON.stringify({ base, bubble, forms, anchorsAll: JSON.parse(anchorsAll) }, null, 2), "utf-8");
note("R5 原始读数（交付气泡 innerText + 四形态 DOM）已落 输出/_scratch/r245_marks_bubble.json");

// R6 出图（1280 与 390），命名不覆盖旧图
await shoot("marks_1280", 1280, 1400);
await shoot("marks_390", 390, 900);

edge.kill();
const hard = fails.filter(x => !x.startsWith("图落盘"));
if (hard.length) {
  console.log(`判读：${hard.length} 条判据不成立 ⇒ 读数作废（RC=3）：${hard.join("；")}`);
  process.exit(3);
}
console.log("判读：R1–R3 成立、四形态 DOM 读数齐、两档图落盘 ⇒ RC=0（屏上像不像引用要我看图，不由 DOM 代判）");
