// 轮 246 呈现面：读者能不能把屏上的编号认回某一张论文卡（卡面编号可见性 + 筛选后的悬空锚点）。
//
// 为什么要量（读码得到的形状，本轮换成实测）：
//  · `Companion.tsx:633` 给 papers 打上**原始下标**，`:634-640` 按 yearFrom/oaOnly/citMin 过滤再排序，
//    `:1303` 出卡时 `id={paper-${i + 1}}`、`:649` 的 paperNo 用同一个原始 i ⇒ 编号绑的是"第几篇"，
//    不是"屏幕上的第几张"。那么两件事要分开量：卡面有没有把编号**露给读者**，以及筛掉一篇之后
//    正文那颗 `#paper-n` 会不会指向一张已经不存在的卡。后者闸门完全看不见（筛选是前端状态）。
//  · 夹具：输出/scripts/ui_card_anchor_server_r246.py（四篇被引数 120/8/45/3，反着排，好让排序真会重排）。
//
// 预登记判据（跑之前写死；下面 C1b/C5b 两处比首版**更严**，不是放宽——理由写在行内）
//  C1 编号标签尺自证（纯字符串，**在 spawn Edge 之前**跑完；首跑把这段放在 spawn 之后，
//     process.exit(2) 撞 Windows 的 libuv 断言 ⇒ 退出码 127 而不是 2，见 §8）：
//     ① 标签尺 labelOf(leafTexts,n)：只有"某个叶子元素的整段文本就是一个号（可带 [] 或尾点）"才算露号；
//        喂 ["4","Frozen lake baselines"] 认 4=True，喂 ["120","2023"] 认 1=False（🔴 首版用"文本里
//        出现等于本号的独立数字"，被 grounded 面板那句「库里 4 篇里有 1 篇…」的 1 误判成 paper-1 露了号
//        ——数字出现≠编号标签，故换成叶子整段全等），喂 ["标题"] 认 1=False。
//     ② 千分位同族负控：token 尺对 "reviews 120 papers" 认 1 必须 False。
//     任一条不符 ⇒ RC=2（尺子没过，产品侧「露没露编号」一律不读）。
//  C0 接线自证：值写进发送框且按钮由 disabled 翻成可用。不过 ⇒ RC=2。
//  C2 基线申报（🔴 在任何点击**之前**读，免得依据面板的文字混进卡面文本）：逐卡 {id→标题, 是否露号}。申报不判红。
//  C3 排序解耦（产品判据）：切「按被引」后**每个 id 的标题逐字不变**；变了 ⇒ RC=3（同一号会跳到另一篇）。
//     DOM 显示顺序变不变只申报。
//  C4 悬空锚点申报（核心读数，不判红）：把「被引 ≥10」一提 ⇒ 被引 8 与 3 的两篇消失；数正文里还剩
//     几颗 `a[href="#paper-n"]` 指向不存在的卡，逐颗点一遍，量
//     {面板宿主卡号 点击前→后, 该号卡是否存在, 点击前后 body 字数差}。
//     🔴 必须比"面板宿主"而不是"有没有面板"：首版只查 `document.querySelector('[data-testid^="cite-"]')`，
//     于是上一次点击留下的旧面板被读成"悬空那颗也 responded"（run2 的假绿）。
//     字数差与"点击前一刻"比，不与筛选前比（筛选本身会删掉两张卡的文字）。
//  C5 仪器有牙（同屏配对正对照，必须成立）：同一状态下点一颗**卡还在且面板宿主不是它**的锚点，
//     面板宿主必须变成它。不成立 ⇒ RC=2（那 C4 的"宿主没变"就分不清是产品沉默还是仪器不动）。
//  C6 两档宽度出图（1280 / 390）字节 > 0，命名 r246_cards_*，不覆盖旧图；图必须亲眼看。
//
// 用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_card_anchor_server_r246.py 8198
//   node 输出/scripts/ui_verify_r246_card_anchor.mjs --base http://127.0.0.1:8198 --port <本地空端口> \
//        --outdir code/yanban/docs/screenshots --prefix r246
// 退出码：0 = C1/C3/C5 成立且 C2/C4 读数与两图齐／2 = 尺子、接线或夹具不过（读数作废）／3 = 产品判据不成立
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8198";
const cdpPort = argv.port || "9660";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r246";
const ROOT = "E:/AIC智能体迁移包";

const sleep = ms => new Promise(r => setTimeout(r, ms));
const fails = [];
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "✓" : "🔴"} ${name}${detail ? `｜${detail}` : ""}`);
  if (!ok) fails.push(name);
};
const note = s => console.log(s);

// ── C1 两把尺先在 Node 侧自证 ────────────────────────────────────────────
// 标签尺：某个叶子元素的整段文本就是一个号（允许 "[3]"、"3."、"【3】" 这类外壳）
function labelOf(leafTexts, n) {
  const pat = /^\s*[\[【(]?\s*(\d{1,2})\s*[\]）.。]?\s*$/;
  return leafTexts.some(t => { const m = pat.exec(String(t)); return m && Number(m[1]) === n; });
}
// token 尺（只用于千分位负控，不再用来判"露号"）
function hasToken(text, n) {
  return String(text).split(/[^0-9]+/).filter(Boolean).includes(String(n));
}
const RULER = [
  { why: "叶子就是一个号 ⇒ 必须认得", got: labelOf(["4", "Frozen lake baselines"], 4), want: true },
  { why: "被引 120/2024 都不许被读成 1", got: labelOf(["120", "2024"], 1), want: false },
  { why: "纯标题没有号", got: labelOf(["Contrastive URL classification"], 1), want: false },
  { why: "带外壳的号也要认得", got: labelOf(["[2]", "A survey"], 2), want: true },
  { why: "千分位同族：120 里的 1 不算", got: hasToken("reviews 120 papers", 1), want: false },
];
let rulerOk = true;
for (const r of RULER) {
  if (r.got !== r.want) { rulerOk = false; note(`  🔴 ${r.why}：得 ${r.got} 要 ${r.want}`); }
}
check("C1 标签尺＋千分位负控自证（5 条）", rulerOk);
if (!rulerOk) {
  console.log("判读：C1 不过 ⇒ RC=2（尺子没自证，产品侧任何『露没露编号』都不许读）");
  process.exit(2);                    // ← 必须早于 spawn(EDGE)：否则 Windows 给 libuv 断言而不是 2
}

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r246card-"));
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

async function shoot(name, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(900);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${prefix}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  check(`图落盘且字节 > 0：${name}`, bytes > 0, `${file}（${bytes} B）`);
  return file;
}

// 逐卡读数：id → 标题、卡内**叶子文本**（喂标签尺）、卡面全文（留档）、top（判显示顺序）
const CARDS = cnt => `(() => {
  const out = [];
  for (let n = 1; n <= ${cnt}; n++) {
    const el = document.getElementById("paper-" + n);
    if (!el) { out.push({ n, exists: false }); continue; }
    const title = ((el.querySelector("div") || {}).textContent || "").trim();
    const leaves = Array.from(el.querySelectorAll("*"))
      .filter(x => x.children.length === 0).map(x => (x.textContent || "").trim()).filter(Boolean);
    out.push({ n, exists: true, title, leaves: leaves.slice(0, 24),
               cardText: (el.innerText || "").replace(/\\s+/g, " ").slice(0, 240),
               top: Math.round(el.getBoundingClientRect().top) });
  }
  return out; })()`;

const PANEL_HOST = `(() => { const el = document.querySelector('[data-testid^="cite-"]');
  if (!el) return null; const card = el.closest('[id^="paper-"]');
  return { testid: el.getAttribute("data-testid"), host: card ? card.id : null }; })()`;

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：本地应用没挂载 ⇒ RC=2（夹具服务没起或 dist 没渲出来）"); edge.kill(); process.exit(2); }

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
  return { tag: box.tagName, value: box.value, want: TEXT, wasDisabled, nowDisabled: btn.disabled }; })()`);
await sleep(250);
const wired = !!typed && !typed.err && typed.value === typed.want &&
  typed.wasDisabled === true && typed.nowDisabled === false;
check("C0 发送框接线（值写进去且按钮由 disabled 翻可用）", wired, JSON.stringify(typed));
if (!wired) { console.log("判读：C0 不过 ⇒ RC=2"); edge.kill(); process.exit(2); }
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return !!b; })()`);

let anchors = 0;
for (let i = 0; i < 40; i++) {
  await sleep(1000);
  anchors = await ev(`document.querySelectorAll('a[href^="#paper-"]').length`);
  const busy = await ev(`!!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (anchors > 0 && !busy) break;
}

const bubble = await ev(`(() => {
  const need = "不用等别人先发";
  const rows = Array.from(document.querySelectorAll(".justify-start"));
  const el = rows.find(r => (r.innerText || "").includes(need));
  if (!el) return null;
  const t = el.innerText || "";
  return { len: t.length, text: t.slice(0, 1400),
    marks: { "[1]": t.includes("[1]"), "[2]": t.includes("[2]"), "[3]": t.includes("[3]"),
             "[4]": t.includes("[4]"), "[1, 2, 3]": t.includes("[1, 2, 3]") },
    anchors: Array.from(el.querySelectorAll('a[href^="#paper-"]')).map(a => a.getAttribute("href")) }; })()`);
check("交付气泡读得到（含负对照那句）", !!bubble && bubble.len >= 80,
  bubble ? `正文=${bubble.len} 字｜anchors=${JSON.stringify(bubble.anchors)}` : "没找到交付行");
if (!bubble) { console.log("判读：交付行没读到 ⇒ RC=2"); edge.kill(); process.exit(2); }
note(`  交付正文里各形态的字面存在：${JSON.stringify(bubble.marks)}`);

// ── C2 基线（先读卡，再点击：点击会往 paper-1 里插一段依据面板，污染卡面文本）──
const nCards = await ev(`document.querySelectorAll('[id^="paper-"]').length`);
check("C2a 卡数与夹具的 papers 数对得上（四篇 ⇒ 四张卡）", nCards === 4, `实读 ${nCards} 张`);
if (nCards !== 4) { console.log("判读：卡数不是 4 ⇒ RC=2（夹具没出四篇，逐卡读数没有意义）"); edge.kill(); process.exit(2); }
const base0 = await ev(CARDS(4));
note("C2b 基线逐卡读数（露号＝卡里有个叶子元素的整段文本就是本卡那一号）：");
for (const c of base0) {
  const shown = c.exists ? labelOf(c.leaves || [], c.n) : null;
  note(`  #paper-${c.n} exists=${c.exists}｜露号=${shown}｜top=${c.top}｜叶子=${JSON.stringify((c.leaves || []).slice(0, 6))}`);
}
const exposed = base0.filter(c => c.exists && labelOf(c.leaves || [], c.n)).length;
note(`  ⇒ 卡面把编号作为标签露给读者的张数：${exposed}/${nCards}（读数，不判红；要拍板的是该不该露）`);

// 点一次角标：locatePaper 会切到 papers 页，两个筛选下拉才进 DOM；同时这也是"卡还在 ⇒ 有反应"的一手证据
const p0 = await clickAndHost(1);
async function clickAndHost(n) {
  const pre = await ev(`(document.body.innerText || "").length`);
  const hostBefore = await ev(PANEL_HOST);
  await ev(`(() => { const a = document.querySelector('a[href="#paper-${n}"]'); if (a) a.click(); return !!a; })()`);
  let host = null;
  for (let i = 0; i < 10; i++) {
    host = await ev(PANEL_HOST);
    if (host && host.host === "paper-" + n) break;
    await sleep(500);
  }
  const post = await ev(`(document.body.innerText || "").length`);
  const cardExists = await ev(`!!document.getElementById("paper-${n}")`);
  return { n, hostBefore, hostAfter: host, cardExists, bodyDelta: post - pre };
}
note(`  基线点击 #paper-1：面板宿主 ${JSON.stringify(p0.hostBefore)} → ${JSON.stringify(p0.hostAfter)}`);
await sleep(800);

// ── C3 切「按被引」：编号→标题 的绑定必须不变 ──────────────────────────────
const setSelect = value => ev(`(() => {
  const sels = Array.from(document.querySelectorAll("select"));
  const want = ${JSON.stringify(value)};
  const s = sels.find(x => Array.from(x.options).some(o => String(o.value) === want));
  if (!s) return { err: "没有含该值的 select", nSelects: sels.length };
  const proto = HTMLSelectElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(s, want);
  s.dispatchEvent(new Event("change", { bubbles: true }));
  return { ok: true, value: s.value }; })()`);
const sres = await setSelect("citations");
check("C3a 排序下拉真的换了值（React 受控 select 走原生 setter + change）",
  !!sres && sres.ok === true && sres.value === "citations", JSON.stringify(sres));
await sleep(1600);
const base1 = await ev(CARDS(4));
let binding = true;
for (let i = 0; i < base0.length; i++) {
  if (base0[i].title !== base1[i].title) {
    binding = false;
    note(`  🔴 #paper-${base0[i].n} 排序前=「${base0[i].title}」→ 排序后=「${base1[i].title}」`);
  }
}
check("C3b 排序后每个 id 的标题逐字不变（编号绑第几篇，不绑屏幕第几张）", binding,
  binding ? "四个 id 全等" : "有 id 换了标题 ⇒ 产品红");
const orderBefore = base0.map(c => c.top).join(",");
const orderAfter = base1.map(c => c.top).join(",");
note(`  DOM 显示顺序读数（各卡 top）：${orderBefore} → ${orderAfter}｜变了=${orderBefore !== orderAfter}`);

// ── C4/C5 提「被引 ≥10」：两篇消失 ⇒ 数悬空锚点 + 逐颗点 ──────────────────
const cset = await setSelect("10");
check("C4a 被引下拉真的换到 ≥10", !!cset && cset.ok === true && cset.value === "10", JSON.stringify(cset));
await sleep(1800);
const cardsAfter = await ev(CARDS(4));
const alive = cardsAfter.filter(c => c.exists).map(c => c.n);
const hrefsNow = JSON.parse(await ev(`JSON.stringify(Array.from(document.querySelectorAll('a[href^="#paper-"]')).map(a => a.getAttribute("href")))`));
const dangling = hrefsNow.map(h => Number(h.replace("#paper-", ""))).filter(n => !alive.includes(n));
note(`  筛选后存活卡号=${JSON.stringify(alive)}｜正文角标=${JSON.stringify(hrefsNow)}`);
note(`  ⇒ 悬空锚点（href 在、卡没了）：${JSON.stringify(dangling)}`);

// C5 正对照：点一颗**活着且当前不是面板宿主**的锚点，宿主必须换成它
const hostNow = await ev(PANEL_HOST);
const liveTarget = alive.find(n => (hostNow && hostNow.host) !== `paper-${n}`);
let posClick = null;
if (liveTarget !== undefined) {
  posClick = await clickAndHost(liveTarget);
  check(`C5 正对照（点 #paper-${liveTarget} ⇒ 面板宿主必须变成 paper-${liveTarget}）`,
    !!posClick.hostAfter && posClick.hostAfter.host === `paper-${liveTarget}`, JSON.stringify(posClick));
  if (!posClick.hostAfter || posClick.hostAfter.host !== `paper-${liveTarget}`) {
    console.log("判读：C5 不过 ⇒ RC=2——点活着的锚点宿主都不动，悬空那格读不出结论");
    edge.kill(); process.exit(2);
  }
} else {
  console.log("判读：找不到「活着且不是当前宿主」的锚点 ⇒ RC=2（正对照没得做，悬空读数不取）");
  edge.kill(); process.exit(2);
}
const dangleRead = [];
for (const n of dangling) {
  const r = await clickAndHost(n);
  dangleRead.push(r);
  note(`  悬空那颗 #paper-${n}：卡存在=${r.cardExists}｜面板宿主 ${JSON.stringify(r.hostBefore && r.hostBefore.host)} → ${JSON.stringify(r.hostAfter && r.hostAfter.host)}｜点击前后 body 字数差=${r.bodyDelta}`);
}

const dump = { base, bubble, nCards, base0, base1, order: { before: orderBefore, after: orderAfter },
  alive, hrefsNow, dangling, p0, posClick, dangleRead };
writeFileSync(path.join(ROOT, "输出/_scratch/r246_card_anchor.json"), JSON.stringify(dump, null, 2), "utf-8");
note("原始读数已落 输出/_scratch/r246_card_anchor.json");

await shoot("cards_1280", 1280, 1400);
await shoot("cards_390", 390, 900);

edge.kill();
const hard = fails.filter(x => !x.startsWith("图落盘"));
if (hard.length) {
  console.log(`判读：${hard.length} 条判据不成立 ⇒ 读数作废（RC=3）：${hard.join("；")}`);
  process.exit(3);
}
console.log(`判读：C1 标签尺自证过、C2 露号 ${exposed}/${nCards}、C3 绑定不变、C5 宿主随点击而换、`
  + `C4 悬空 ${dangling.length} 颗逐颗量过（宿主不动＝屏上没解释）、两档图落盘 ⇒ RC=0`);
