// 轮 278 S1 只读量尺：把 2/3/4/5 列 markdown 表格在**现役构建**（轮 277 已改成定宽布局）上量一遍，
// 判「这记修法有没有在多列表格上引入新的坏」——未决 50 第一格。
//
// 为什么量它：轮 277 全部判据（K1–K4、6em）来自**一张两列表**，而 `.report-prose table{table-layout:fixed;
// width:100%}` 是 `.report-prose` 下的**全域作用域**；列越多，每列从 100% 里分到的越少。这不是新课题，
// 是那记修法自己的下游风险（v37 的 S1 就是它）。
//
// 两臂（同一份夹具、同一次出货，只改一处 CSS）：
//   FIX  ＝ 不注入，产品现役 CSS（定宽＋首列 6em）。
//   AUTO ＝ 注入 `.report-prose table{table-layout:auto;width:auto}` ＋首列 `width:auto`（带 !important），
//            即把轮 277 之前那个「这两条声明根本不存在」的状态复现回来（改前 computed 就是 auto/auto）。
//   🔴 为什么必须有 AUTO 这条对照臂：只看 FIX 红了，分不清是「定宽引入的」还是「多列本来就崩」——
//      两臂同坏＝既有问题（记未决不记成本轮修法红），只有 FIX 坏而 AUTO 不坏＝本轮修法引入。
//
// 预登记判据（跑之前写死，跑完不改口）
//   M0 纯字符串自检跑在 spawn(EDGE) **之前**（轮 246 实测：之后 exit(2) 撞 Windows libuv 断言变 127）：
//      两臂 id 唯一；AUTO 的每个选择器都含 `.report-prose`（作用域不外溢到 Companion.tsx 那张结果表）；
//      哨兵含 "KDD"；期望列数集 = [2,3,4,5] 且互不相同。
//   M1 认路：交付气泡里**恰好 4 张** <table>，且逐张现读的列数集合 == {2,3,4,5}（不是假设）。
//      【修尺记录（run1 判红之后，坏档 输出/_logs/r278_s1_multicol_run1.log 留着）】：列数原先按
//      querySelectorAll("tr:first-child th, tr:first-child td") 计数——tr:first-child 在 thead 与 tbody
//      里**各命中一次**（两处都是各自父节点的第一个 tr），列数被数成两倍，M1 读到 [3,4,8,10] ⇒ RC=2、
//      整份读数作废（没有替我把"读不到 2/3/4/5"读成"产品没有多列表格"）。正解＝文档顺序第一个 tr 的单元格数。
//      🔴 这不是放宽：列数仍然现读、仍然必须凑齐 2/3/4/5，且改的是**计数表达式**不是判据强度。
//      对不上 ⇒ RC=2 并印出实际列数集，不替夹具把"少一张"读成"产品没有多列表格"。
//   M2 尺子有牙（用 2 列那张**对照表**，期望值来自轮 277 实测，不是现编）：
//      390 档 AUTO 压碎数 ≥ 1（轮 277 基线量到 2 枚：表头「形状」2/2 ＋正文「一句话」3/3）
//      且 390 档 FIX 压碎数 == 0（轮 277 `--postfix` 档两档都量到 0 枚）。
//      两臂读成同一个数 ⇒ 这把尺此刻没有分辨力 ⇒ RC=2，**多列那一半读数全部作废**。
//   M3 注入落地（只 AUTO 臂）：读回 CSSOM——≥1 条规则、每条声明非空、每条选择器在当前文档命中 ≥1 个元素。
//      🔴 不用"布局变没变"当落地证据（轮 277 的 M4 修尺记录：「落地了但这一维不跟着变」是合法读数）。
//   M4 撤得干净：AUTO 臂读完即删 <style>，回读 `.report-prose table` 的 table-layout 必须回到 fixed。
//   逐表读数（390 与 1280 各算一次，🔴 不相加不合并、不并成一句"接住率"）：
//      B1 一字一行格数（行盒数 == 字符数 且 字符数 > 1；沿用轮 277 的恒等式）
//      B2 撑破格数（cell.scrollWidth > cell.clientWidth + 1）——顺带答未决 50 第三格（5 列那张塞了
//         一格 `https://arxiv.org/abs/2401.01234` 这种不可断长串）
//      B3 表宽是否超出正文容器（table.getBoundingClientRect().width > 父级 clientWidth + 1）
//      B4 页面横向溢出（documentElement.scrollWidth > innerWidth + 1）
//   判读／RC：2 = M1–M4 任一不过（仪器坏，读数作废）
//            3 = 存在一张**多列表**（≥3 列）在某档上 FIX 有 B1/B2/B3/B4 任一项坏而 AUTO 同项不坏 ⇒ 轮 277 的修法引入
//            0 = 上面不成立（含「两臂同坏」——那是既有问题，本轮如实报数并登记未决，不冒充修法红，也不读成没问题）
//   天花板（写死）：① 列数是**夹具造的**，线上此刻只有 2 列表（轮 276 `cols_hist` 现读全是 2 列）⇒
//      本尺答的是"若来了多列表会怎样"，不是"线上已经坏了"；② B1 是行盒恒等式，不含目视好坏；
//      ③ AUTO 臂是用 !important 反推的改前状态，不是 `git show` 出来的旧字节（旧 CSS 里没有这两条声明，
//      所以 computed 同为 auto；若产品还有第三条我没想到的声明在起作用，两臂差值就不能全额归因给定宽）；
//      ④ 全程本地夹具服务，线上那一屏没量过。
import { mkdirSync, writeFileSync, mkdtempSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const ROOT = "E:/AIC智能体迁移包";
const base = argv.base || "http://127.0.0.1:8278";
const cdpPort = argv.port || "9778";
const shotdir = argv.shotdir || path.join(ROOT, "输出/_scratch/r278_multicol");
const jsonOut = argv.json || path.join(ROOT, "输出/_scratch/r278_multicol_shape.json");
const prefix = argv.prefix || "r278mc";
const SENTINEL = "KDD Cup 99";
const TEXT = "用一句话说明图神经网络在异常检测里最常用的一个公开数据集是什么，不要展开。";
const P = ".report-prose ";
const EXPECT_COLS = [2, 3, 4, 5];

const ARMS = [
  { id: "FIX", css: "", note: "产品现役 CSS（轮 277：定宽＋首列 6em），不注入" },
  { id: "AUTO", note: "反推轮 277 之前的状态（两条声明都不存在 ⇒ computed auto）",
    css: `${P}table{table-layout:auto !important;width:auto !important}`
       + `${P}th:first-child,${P}td:first-child{width:auto !important}` },
];

// ---- M0 纯字符串自检（必须在 spawn 之前）----
{
  const bad = [];
  if (new Set(ARMS.map(a => a.id)).size !== ARMS.length) bad.push("臂 id 重复");
  if (EXPECT_COLS.length !== new Set(EXPECT_COLS).size) bad.push("期望列数有重复");
  if (!SENTINEL.includes("KDD")) bad.push("哨兵串写错");
  for (const a of ARMS.filter(x => x.css)) {
    const sels = (a.css.match(/(^|[};])\s*([^{]+)\{/g) || []).map(x => x.replace(/^[};]\s*/, "").replace(/\{$/, "").trim());
    if (!sels.length) bad.push(`${a.id} 解析不出选择器`);
    for (const s of sels) if (!s.includes(".report-prose")) bad.push(`${a.id} 选择器越界：${s}`);
  }
  if (bad.length) { console.log(`判读：M0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log(`✓ M0 纯字符串自检（${ARMS.length} 臂、作用域全限定 .report-prose、期望列数 ${EXPECT_COLS.join("/")}，在 spawn 之前）`);
}

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
mkdirSync(shotdir, { recursive: true });
const profile = mkdtempSync(path.join(tmpdir(), "r278mc-"));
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

const MEASURE = `(() => {
  const rows = Array.from(document.querySelectorAll(".justify-start"));
  const el = rows.find(r => (r.innerText || "").includes(${JSON.stringify(SENTINEL)}));
  if (!el) return { found: false, rowCount: rows.length };
  const ts = Array.from(el.querySelectorAll("table"));
  const tables = ts.map((t, ti) => {
    const cells = [];
    Array.from(t.querySelectorAll("tr")).forEach((tr, ri) =>
      Array.from(tr.querySelectorAll("th,td")).forEach((c, ci) => {
        const rg = document.createRange(); rg.selectNodeContents(c);
        const rects = Array.from(rg.getClientRects()).filter(x => x.height > 0 && x.width > 0);
        const txt = (c.innerText || "").replace(/\\s+/g, "");
        cells.push({ ri, ci, tag: c.tagName, txt, chars: txt.length, lines: rects.length,
                     w: Math.round(c.getBoundingClientRect().width * 10) / 10,
                     crushed: rects.length === txt.length && txt.length > 1,
                     over: c.scrollWidth > c.clientWidth + 1,
                     scrollW: c.scrollWidth, clientW: c.clientWidth });
      }));
    // 列数＝文档顺序里第一个 tr（表头行）的单元格数；正解来历见文件头「修尺记录（run1 判红之后）」。
    const firstRow = t.querySelector("tr");
    const cols = firstRow ? firstRow.querySelectorAll("th,td").length : 0;
    return { ti, cols, nRows: t.querySelectorAll("tr").length,
             tableW: Math.round(t.getBoundingClientRect().width * 10) / 10,
             hostW: t.parentElement ? t.parentElement.clientWidth : null,
             layout: getComputedStyle(t).tableLayout, width: getComputedStyle(t).width,
             firstColW: ((cells.find(c => c.ri === 0 && c.ci === 0) || {}).w), cells };
  });
  return { found: true, nTables: ts.length, tables,
           scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth };
})()`;

const stat = t => {
  const crushed = t.cells.filter(c => c.crushed).map(c => `${c.tag}[r${c.ri}c${c.ci}]「${c.txt}」=${c.lines}行`);
  const overs = t.cells.filter(c => c.over).map(c => `${c.tag}[r${c.ri}c${c.ci}]「${c.txt.slice(0, 18)}」${c.scrollW}/${c.clientW}`);
  return {
    cols: t.cols, b1: crushed.length, crushed,
    b2: overs.length, overs,
    b3: t.hostW != null && t.tableW > t.hostW + 1,
    b4: null, tableW: t.tableW, hostW: t.hostW, layout: t.layout, firstColW: t.firstColW,
    maxLines: Math.max(0, ...t.cells.map(c => c.lines)),
  };
};

const LANDING = `(() => {
  const s = document.getElementById("r278arm");
  if (!s || !s.sheet) return { ok: false, why: "style 元素或它的 sheet 不在文档里", rules: 0 };
  const rules = Array.from(s.sheet.cssRules).map(r => ({ sel: r.selectorText || "", decl: r.style ? r.style.cssText : "" }));
  const empty = rules.filter(r => !r.decl).map(r => r.sel);
  const unhit = rules.filter(r => { try { return document.querySelectorAll(r.sel).length < 1; } catch { return true; } }).map(r => r.sel);
  return { ok: rules.length > 0 && empty.length === 0 && unhit.length === 0, rules: rules.length, empty, unhit };
})()`;

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：本地应用没挂载 ⇒ RC=2（夹具服务没起或 dist 没渲出来）"); edge.kill(); process.exit(2); }

const typed = await ev(`(() => {
  const btn = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (!btn) return { err: "没有发送按钮" };
  const wasDisabled = btn.disabled;
  let host = btn.parentElement, box = null;
  for (let up = 0; up < 5 && host && !box; up++, host = host.parentElement) box = host.querySelector("input,textarea");
  if (!box) return { err: "发送按钮附近 5 层内没有输入控件", wasDisabled };
  box.focus();
  const proto = box.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(box, ${JSON.stringify(TEXT)});
  box.dispatchEvent(new Event("input", { bubbles: true }));
  return { value: box.value, wasDisabled, nowDisabled: btn.disabled }; })()`);
await sleep(250);
const wired = !!typed && !typed.err && typed.value === TEXT && typed.wasDisabled === true && typed.nowDisabled === false;
check("R0 发送框接线（值写进去、按钮由 disabled 翻成可用）", wired, JSON.stringify(typed));
if (!wired) { console.log("判读：R0 不过 ⇒ RC=2（交互通道没接上）"); edge.kill(); process.exit(2); }
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return !!b; })()`);

let first = null;
for (let i = 0; i < 40; i++) {
  await sleep(1000);
  first = await ev(MEASURE);
  const busy = await ev(`!!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (first && first.found && first.nTables >= 1 && !busy) break;
}
const colsNow = first && first.found ? (first.tables || []).map(t => t.cols).sort((a, b) => a - b) : [];
check("M1 气泡里恰好 4 张表且列数集 == 2/3/4/5（现读，不是假设）",
  !!first && first.found && first.nTables === 4 && JSON.stringify(colsNow) === JSON.stringify(EXPECT_COLS),
  first ? `nTables=${first.nTables}｜列数=${JSON.stringify(colsNow)}` : "没读到");
if (!(first && first.found && first.nTables === 4)) {
  note(await ev(`JSON.stringify({ tables: document.querySelectorAll("table").length,
    busy: !!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止"),
    bubble: (Array.from(document.querySelectorAll(".justify-start")).map(r => (r.innerText||"").slice(0,80))) })`).catch(() => "诊断也读不到"));
  console.log("判读：M1 不过 ⇒ RC=2（夹具没出货成四张表，多列读数全作废）");
  edge.kill(); process.exit(2);
}

const results = {};
let ctlFix390 = null, ctlAuto390 = null;
for (const W of [390, 1280]) {
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: W === 390 ? 900 : 1400, deviceScaleFactor: 1, mobile: false });
  await sleep(900);
  results[W] = {};
  for (const arm of ARMS) {
    if (arm.css) {
      await ev(`(() => { const s = document.createElement("style"); s.id = "r278arm"; s.textContent = ${JSON.stringify(arm.css)};
        document.head.appendChild(s); return !!document.getElementById("r278arm"); })()`);
      await sleep(700);
      const land = await ev(LANDING);
      check(`M3 ${arm.id}@${W} 注入落地（CSSOM ${land.rules} 条，声明全非空且选择器全命中）`, land.ok === true,
        JSON.stringify({ empty: land.empty, unhit: land.unhit }).slice(0, 200));
      if (!land.ok) { console.log(`判读：M3 不过 ⇒ RC=2（${arm.id} 的样式没落到被测文档，这一臂读数作废）`); edge.kill(); process.exit(2); }
    }
    const m = await ev(MEASURE);
    if (!m.found || m.nTables !== 4) {
      console.log(`判读：M1 中途失守（${arm.id}@${W} 读到 ${m.nTables} 张）⇒ RC=2`); edge.kill(); process.exit(2);
    }
    const per = m.tables.map(t => { const s = stat(t); s.b4 = m.scrollW > m.innerW + 1; return { ti: t.ti, cols: t.cols, s }; });
    results[W][arm.id] = { per, innerW: m.innerW, scrollW: m.scrollW };
    for (const p of per) {
      note(`  ${arm.id}@${W}｜表#${p.ti}（${p.cols} 列）｜B1 一字一行=${p.s.b1}[${p.s.crushed.join("；")}]`
        + `｜B2 撑破=${p.s.b2}[${p.s.overs.join("；")}]｜B3 表宽超容器=${p.s.b3 ? "是" : "否"}（表 ${p.s.tableW}／宿主 ${p.s.hostW}）`
        + `｜B4 页面横溢=${p.s.b4 ? "是" : "否"}｜最大行盒=${p.s.maxLines}｜layout=${p.s.layout}｜首列宽=${p.s.firstColW}`);
    }
    if (arm.css) {
      await ev(`(() => { const s = document.getElementById("r278arm"); if (s) s.remove(); return !document.getElementById("r278arm"); })()`);
      await sleep(600);
      const back = await ev(`getComputedStyle(document.querySelector(".report-prose table")).tableLayout`);
      check(`M4 ${arm.id}@${W} 撤得干净（回读 table-layout 回到产品值 fixed）`, back === "fixed", `回读 ${back}`);
      if (back !== "fixed") { console.log(`判读：M4 不过 ⇒ RC=2（上一臂污染下一臂）`); edge.kill(); process.exit(2); }
    }
    if (W === 390) {
      const c = results[W][arm.id].per.find(p => p.cols === 2);
      if (arm.id === "FIX") ctlFix390 = c ? c.s.b1 : null;
      if (arm.id === "AUTO") ctlAuto390 = c ? c.s.b1 : null;
    }
    if (arm.id === "FIX") {
      const { data } = await send("Page.captureScreenshot", { format: "png" });
      writeFileSync(path.join(shotdir, `${prefix}_FIX_${W}.png`), Buffer.from(data, "base64"));
    }
  }
}
check("M2 尺子有牙：2 列对照表在 390 档两臂不同形（AUTO ≥1 枚＝轮 277 基线量到 2；FIX == 0 枚＝轮 277 postfix 量到 0）",
  ctlAuto390 >= 1 && ctlFix390 === 0, `AUTO=${ctlAuto390}｜FIX=${ctlFix390}`);
if (!(ctlAuto390 >= 1 && ctlFix390 === 0)) {
  console.log("判读：M2 不过 ⇒ RC=2（对照表两臂读成同一个数 ⇒ 这把尺没分辨力，多列读数全作废）");
  edge.kill(); process.exit(2);
}

const worse = [];
for (const W of [390, 1280]) {
  for (const p of results[W].FIX.per) {
    if (p.cols <= 2) continue;
    const a = results[W].AUTO.per.find(x => x.ti === p.ti);
    const badF = [p.s.b1 > 0, p.s.b2 > 0, p.s.b3, p.s.b4], badA = [a.s.b1 > 0, a.s.b2 > 0, a.s.b3, a.s.b4];
    const names = ["B1 一字一行", "B2 撑破", "B3 表宽超容器", "B4 页面横溢"];
    for (let k = 0; k < 4; k++) if (badF[k] && !badA[k]) worse.push(`表#${p.ti}(${p.cols}列)@${W} ${names[k]}`);
  }
}
const bothBad = [];
for (const W of [390, 1280]) {
  for (const p of results[W].FIX.per) {
    if (p.cols <= 2) continue;
    const a = results[W].AUTO.per.find(x => x.ti === p.ti);
    if (p.s.b1 > 0 && a.s.b1 > 0) bothBad.push(`表#${p.ti}(${p.cols}列)@${W} B1 两臂都有（FIX ${p.s.b1}／AUTO ${a.s.b1}）`);
  }
}
writeFileSync(jsonOut, JSON.stringify({ base, SENTINEL, expectCols: EXPECT_COLS, ctlFix390, ctlAuto390, results, worse, bothBad }, null, 1));
note(`原始读数已落 ${jsonOut}（逐格行盒、宽度、溢出、图都在里面）`);
if (fails.length) { console.log(`判读：M 判据有 ${fails.length} 条没过 ⇒ RC=2｜${fails.join("；")}`); edge.kill(); process.exit(2); }
if (worse.length) {
  console.log(`判读：修法引入的新坏 ${worse.length} 处 ⇒ RC=3（未决 50 第一格成立，轮 277 的定宽在多列上把 AUTO 不坏的那几格弄坏了）｜${worse.join("；")}`);
  edge.kill(); process.exit(3);
}
console.log(`判读：多列表在两档上都没有「FIX 坏而 AUTO 不坏」⇒ RC=0（修法没引入新红）`
  + `${bothBad.length ? `｜另有 ${bothBad.length} 处**两臂同坏**＝既有问题，不记成本轮修法红，须登记未决：${bothBad.join("；")}` : "｜也没有两臂同坏"}`);
edge.kill(); process.exit(0);
