// 轮 190 U14 回收站视图：计数必须来自后端、状态能写回来也能读回来、恢复真的回到池子里、390 档不溢出。
//
// 用法：node 输出/scripts/ui_verify_r190_trash.mjs --base http://127.0.0.1:8173 --port 9453 \
//         --outdir code/yanban/docs/screenshots --prefix r190
// 退出码：0 = 判据全绿且出图；2 = 连不上/没挂载；3 = 有判据不成立（读数作废，不报喜）
//
// 🔴 期望值一律从 node 侧直接 HTTP 问后端拿，不从 DOM 数：
//    "屏上显示 1 篇" 与 "后端 rejected 名单长度 1" 是两个独立来源，两边对得上才叫"计数来自后端"。
//    只数 DOM 的话，前端把常量写死成 1 也会绿（r183 那轮筛选器就是被"从 DOM 数"骗过一次）。
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8173";
const cdpPort = argv.port || "9453";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const REASON = "R190SENTINEL不需要这类方法";   // 只有真走后端往返才会出现在回收站条目里

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r190trash-"));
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
  if (scrollSel) await ev(`(() => { const el = document.querySelector('${scrollSel}');
    if (el) el.scrollIntoView({ block: "center" }); return 1; })()`);
  await sleep(500);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${argv.prefix || "r190"}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
}

const COMPOSER = `input[placeholder^="说说你想研究"]`;
const TOGGLE = `[data-testid="trash-toggle"]`;

// 一把读回：开关文案与数字、卡片数、回收站条目数与文本、恢复键分布、横向溢出
const readAll = () => ev(`(() => {
  const t = document.querySelector('${TOGGLE}');
  const txt = t ? (t.textContent || "").replace(/\\s+/g, " ").trim() : null;
  const m = /已排除\\s*(\\d+)\\s*篇/.exec(txt || "");
  const list = document.querySelector('[data-testid="trash-list"]');
  const entries = list ? Array.from(list.querySelectorAll('[data-testid="trash-restore"]')).length : 0;
  const num = (s, sel) => document.querySelectorAll(sel).length;
  return { toggleText: txt, toggleN: m ? Number(m[1]) : null, toggleVisible: !!t && t.offsetParent !== null,
    listVisible: !!list && list.offsetParent !== null, trashEntries: entries,
    trashText: list ? (list.textContent || "").replace(/\\s+/g, " ").trim() : "",
    cards: num(0, '[id^="paper-"]'),
    cardRestore: num(0, '[data-testid="card-restore"]'),
    rejectBtns: Array.from(document.querySelectorAll("button")).filter(b => (b.textContent || "").includes("不感兴趣")).length,
    overflowX: document.documentElement.scrollWidth - window.innerWidth }; })()`);

// 后端侧真值：node 直接问 HTTP，与上面那份 DOM 读数完全无关
async function backend(pid, status) {
  const url = `${base}/companion/paper/${pid}` + (status ? `?status=${status}` : "");
  const r = await fetch(url);
  if (!r.ok) throw new Error(`后端 ${url} ⇒ ${r.status}`);
  const j = await r.json();
  return (j.papers || []).map(p => ({ id: p.id, title: p.title, status: p.status, fb: p.user_feedback ?? p.reason ?? "" }));
}

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }

// prompt 是产品自己用来收"为什么不感兴趣"的通道；headless 里没人打字，
// 这里替它填一句哨兵理由——理由要能出现在回收站条目里，才证明它真的过了后端一遭。
await ev(`window.prompt = () => ${JSON.stringify(REASON)}; 1`);

await ev(`(() => { const i = document.querySelector('${COMPOSER}');
  const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
  d.set.call(i, "我们实验室在做光伏功率预测，我想找一个还没人做的点");
  i.dispatchEvent(new Event("input", { bubbles: true })); return 1; })()`);
await ev(`(() => { const i = document.querySelector('${COMPOSER}');
  i.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); return 1; })()`);

let s = null;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  s = await readAll();
  if (s.cards > 0) break;
}
check("跑完一轮后结果表有卡片（桩检索真的入了库）", s.cards === 3, `cards=${s.cards}（期望 3）`);

// project_id：从前端自己发出的那条 ?status=rejected 请求里读（读不到=前端根本没向后端要过名单）
const pidInfo = await ev(`(() => {
  const e = performance.getEntriesByType("resource").map(x => x.name)
    .filter(n => /\\/companion\\/paper\\/[^/]+\\?status=rejected/.test(n));
  const m = e.length ? /\\/companion\\/paper\\/([^/?]+)\\?status=rejected/.exec(e[0]) : null;
  return { pid: m ? decodeURIComponent(m[1]) : "", asked: e.length }; })()`);
check("前端确实向后端要过 rejected 名单（不是自己从 papers 数）", !!pidInfo.pid && pidInfo.asked >= 1,
  `pid=${pidInfo.pid} 该请求发了 ${pidInfo.asked} 次`);

const pool0 = await backend(pidInfo.pid, "");
const rej0 = await backend(pidInfo.pid, "rejected");
check("开局：后端池子 3 篇、回收站 0 篇", pool0.length === 3 && rej0.length === 0, `pool=${pool0.length} rej=${rej0.length}`);
check("开局：开关显示「已排除 0 篇」且可见", s.toggleVisible && s.toggleN === 0, `文案="${s.toggleText}"`);

// 两种点法要分开：clickByLabel 点"某个容器里第 nth 个含某字样的按钮"，
// clickSel 直接点 selector 命中的那个元素本身。
// 🔴 首跑就是把开关（它自己就是 <button>）交给 clickByLabel，`host.querySelectorAll("button")` 恒空
//    ⇒ 返回 "none"、列表从来没展开过，后面 10 条判据全是被这条仪器坑带红的，不是产品红。
const clickByLabel = (sel, label, nth) => ev(`(() => {
  const host = ${sel ? `document.querySelector('${sel}')` : "document"};
  if (!host) return "none";
  const b = Array.from(host.querySelectorAll("button")).filter(x => (x.textContent || "").includes(${JSON.stringify(label)}))[${nth ?? 0}];
  if (!b) return "none"; b.click(); return b.textContent.trim(); })()`);
const clickSel = sel => ev(`(() => { const el = document.querySelector('${sel}');
  if (!el) return "none"; el.click(); return (el.textContent || "").replace(/\\s+/g, " ").trim(); })()`);

// ① 卡片上点「不感兴趣」
const c1 = await clickByLabel("", "不感兴趣", 0);
check("卡片上有「不感兴趣」按钮并点到了", c1 !== "none", `按钮="${c1}"`);
await sleep(900);
s = await readAll();
let rej1 = await backend(pidInfo.pid, "rejected");
check("排除 1 篇：后端 rejected 名单真的多出 1 条", rej1.length === 1, `rej=${rej1.length} 标题=${rej1[0] && rej1[0].title}`);
check("排除 1 篇：开关上的数字跟着变（数字来自后端，不是写死）", s.toggleN === 1, `开关="${s.toggleText}" 后端=${rej1.length}`);
check("排除 1 篇：卡片按钮换成「恢复」", s.cardRestore === 1, `card-restore=${s.cardRestore}`);
check("排除 1 篇：那句理由落到后端（过了一遭写侧，不是本地假状态）",
  !!rej1[0] && String(rej1[0].fb).includes("R190SENTINEL"), `后端回的 reason="${rej1[0] && rej1[0].fb}"`);

// ② 打开回收站看列表（开关自己就是那颗 button ⇒ 用 clickSel）
const t1 = await clickSel(TOGGLE);
await sleep(800);
s = await readAll();
check("点开关后回收站列表展开且条目数 == 后端名单长度",
  t1 !== "none" && s.listVisible && s.trashEntries === rej1.length, `条目=${s.trashEntries} 后端=${rej1.length} 展开=${s.listVisible}`);
check("回收站条目里能看到那篇标题与当时写的理由",
  s.trashText.includes(rej1[0].title) && s.trashText.includes("R190SENTINEL"), `文本前 90 字=${s.trashText.slice(0, 90)}`);

await shoot("trash_1280", 1280, 1500, TOGGLE);

// ③ 再排一篇 → 数字必须是 2（若代码把 1 写死，这一步就红）
const c2 = await clickByLabel("", "不感兴趣", 0);
await sleep(900);
s = await readAll();
const rej2 = await backend(pidInfo.pid, "rejected");
check("再排一篇：后端名单 2 条", c2 !== "none" && rej2.length === 2, `按钮="${c2}" rej=${rej2.length}`);
check("再排一篇：开关数字 == 后端条数（2，不是上一次的 1）", s.toggleN === rej2.length, `开关="${s.toggleText}" 后端=${rej2.length}`);
check("再排一篇：列表条目数也 == 后端条数", s.listVisible && s.trashEntries === rej2.length,
  `条目=${s.trashEntries} 后端=${rej2.length}`);

// ④ 从回收站恢复一条 → 回到池子，按钮换回「不感兴趣」
const r1 = await clickByLabel('[data-testid="trash-list"]', "恢复", 0);
await sleep(1000);
s = await readAll();
const rej3 = await backend(pidInfo.pid, "rejected");
const pool3 = await backend(pidInfo.pid, "");
check("回收站点「恢复」：后端 rejected 少 1 条", r1 !== "none" && rej3.length === 1, `按钮="${r1}" rej=${rej3.length}`);
// 🔴 默认名单（不带 status）本来就含被排除的那几篇——`paper_memory.list_papers` 的 status=None 分支不过滤
//    （companion/memory/paper_memory.py:66-71）。上一版判据写成"池子 + 回收站 == 3"，等于把同一行算了两遍，
//    红了是仪器错不是产品错。真判据：恢复的那一篇在全量名单里 status 变了、且全量里 rejected 数 == 回收站数。
const restoredId = rej2.map(p => p.id).find(id => !rej3.some(q => q.id === id));
const restoredRow = pool3.find(p => p.id === restoredId);
check("恢复后：那一篇在全量名单里的 status 不再是 rejected",
  !!restoredId && !!restoredRow && restoredRow.status !== "rejected",
  `restoredId=${restoredId} status=${restoredRow && restoredRow.status}`);
check("恢复后：全量名单仍是 3 篇，其中 rejected 数 == 回收站条数（同口径不自相矛盾）",
  pool3.length === 3 && pool3.filter(p => p.status === "rejected").length === rej3.length,
  `全量=${pool3.length} 其中rejected=${pool3.filter(p => p.status === "rejected").length} 回收站=${rej3.length}`);
check("恢复后：开关数字 == 后端条数", s.toggleN === rej3.length, `开关="${s.toggleText}" 后端=${rej3.length}`);
// 三张卡：1 张仍是 rejected（卡上显示"恢复"），2 张回到池子（卡上显示"不感兴趣"）。
check("恢复后：卡片按钮分布与后端状态一致（2 颗「不感兴趣」+ 1 颗卡上「恢复」）",
  s.rejectBtns === 2 && s.cardRestore === 1, `不感兴趣=${s.rejectBtns} 恢复键=${s.cardRestore}`);

const r2 = await clickByLabel('[data-testid="trash-list"]', "恢复", 0);
await sleep(1000);
s = await readAll();
const rej4 = await backend(pidInfo.pid, "rejected");
check("全部恢复：后端 rejected 归零", r2 !== "none" && rej4.length === 0, `rej=${rej4.length}`);
check("全部恢复：开关回到「已排除 0 篇」且三张卡都是「不感兴趣」",
  s.toggleN === 0 && s.rejectBtns === 3 && s.cardRestore === 0,
  `开关="${s.toggleText}" 不感兴趣=${s.rejectBtns} 恢复键=${s.cardRestore}`);
// 正向对照：名单空了，展开态也不该消失——否则用户会以为"入口没了"。
// （此刻列表是开着的，再点开关会变成"收起"，所以这里直接读现状，不再点。）
check("正向对照：0 篇时列表仍展开并给出空态文案",
  s.listVisible && s.trashEntries === 0 && s.trashText.includes("还没有排除过任何论文"),
  `展开=${s.listVisible} 条目=${s.trashEntries} 文本="${s.trashText.slice(0, 40)}"`);

await shoot("trash_restored_1280", 1280, 1500, TOGGLE);

// ⑤ 窄屏：右栏默认收起，先拉开抽屉再量溢出与开关可达性
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await sleep(700);
const drawer = await ev(`(() => {
  const b = Array.from(document.querySelectorAll("button"))
    .find(x => /论文·知识库|收起面板/.test(x.textContent || ""));
  if (!b) return "none"; b.click(); return b.textContent.trim(); })()`);
await sleep(800);
const n0 = await readAll();
const nb0 = await backend(pidInfo.pid, "rejected");
await clickByLabel("", "不感兴趣", 0);
await sleep(1000);
const n1 = await readAll();
const nb1 = await backend(pidInfo.pid, "rejected");
await shoot("trash_390", 390, 844, TOGGLE);
check("390 档：拉开抽屉后开关可见且横向溢出 0",
  drawer !== "none" && n0.toggleVisible && n0.overflowX === 0 && n1.overflowX === 0,
  `开关="${drawer}" 恢复后overflowX=${n0.overflowX} 排除后=${n1.overflowX}`);
// 🔴 窄屏这一步接在"全部恢复"之后，起点是动态的（这里实测是 0），所以判据写"比后端多 1 且开关==后端"，
//    不写死 1——上一版写死 1 时它是在替仪器的状态变化买单，不是产品错。
check("390 档：窄屏排除一篇后数字 == 后端条数（且确实 +1）",
  nb1.length === nb0.length + 1 && n1.toggleN === nb1.length,
  `开关="${n1.toggleText}" 后端 ${nb0.length}→${nb1.length}`);

console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
edge.kill();
ws.close();
process.exit(fails.length ? 3 : 0);
