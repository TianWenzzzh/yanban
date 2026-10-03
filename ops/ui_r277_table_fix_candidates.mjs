// 轮 277 S1 只读量尺：条 36 那张「形状 | 内容」小表格在窄屏被压成一字一行——**候选修法先量再选**。
//
// 为什么是量尺不是判定：上一场（轮 276）的 J1 只量了**首列表头**那一格，看图才发现
// 首列**正文**格（「一句话」3 字）390 档折成 3 行、1280 档也在折——那两格 J1 一个字都没覆盖。
// 所以本尺把判据换成「对**每一个格**都算」的一字一行识别，再把候选修法逐条量一遍，
// 拿实测的命中率决定改哪一条，不拍脑袋选 table-layout / min-width / overflow-x。
//
// 🔴 作用域：候选一律带 `.report-prose` 前缀（将来真要发的 CSS 就是这个作用域）。
//    轮 276 的 J3 注入写的是裸 `table{…}`，会连 Companion.tsx:1204 那张结果表一起吃掉——
//    那比产品实际修法宽，量出来的"修好了"不能直接外推。M0 会把这条钉住。
//
// 预登记判据（跑之前写死，跑完不改口）
//   M0 纯字符串自检跑在 spawn(EDGE) **之前**（轮 246 实测：之后 exit(2) 撞 Windows libuv 断言变 127）：
//      候选 id 唯一且 ≥5 个；除基线外每条 CSS 的**每个选择器**都含 `.report-prose`；哨兵含 "KDD"。
//   M1 夹具接上：交付气泡含哨兵**且**里面真有 <table>（表格经产品清洗链出过货）。
//   M2 尺子有牙·负向：基线 C0 在 **390** 档必须读到 ≥1 枚「一字一行」格（lines==chars 且 chars>1）。
//      读到 0 ⇒ 这份夹具此刻不在被测状态，本尺一切"修好了/没修好"作废（RC=2），不读成"产品已经好了"。
//   M3 尺子有牙·正向：同屏第二列表头「内容」同为 2 字，行盒数必须 == 1 ⇒ 证明量的是列宽不是"字少必折"。
//   M4 注入真的落地：读回 CSSOM——该 <style> 至少有 1 条规则、每条的**声明非空**（浏览器不支持的声明会在解析时
//      被丢掉 ⇒ cssText 为空）、且每条**选择器在当前文档里命中 ≥1 个元素**（§0.9：先问它在被测那一侧从哪个字节读得到）。
//      【修尺记录（run1 判红之后，run1 日志留着）】：M4 原先写作「它要改的那个计算样式必须与基线不同」，run1 实测把
//      C6（width:max-content，落地了、也命中了，但表宽没跟着动）读成"注入没落地"⇒ RC=2。两种成因动作相反
//      （一种要修仪器，一种是候选本身无效＝读数），所以判据改指 CSSOM＋命中，"布局变没变"降成申报值 moved。
//      这不是放宽：解析不出规则、声明被丢、选择器一个都不命中，M4 照样判红。
//   M5 撤得干净：每条候选读完即删 <style>，并读回该项已回到基线值 ⇒ 否则下一条的读数被污染
//      （moved=false 的候选这一条是平凡成立，日志里如实标"平凡通过"）。。
//   逐候选四格（390 与 1280 各算一次，🔴 不相加不合并）：
//      K1 首列表头不被压成一字一行（沿用 r247 J1 那一格，反向口径）
//      K2 **每一格**都不是一字一行（这是 J1 没覆盖的那两格）
//      K3 页面不横向溢出（documentElement.scrollWidth <= innerWidth + 1）
//      K4 第二列没被挤成一字一行（副作用轴）
//      另记 two 项副作用读数（不当判据）：表内横滚 tableScrollW>tableClientW+1、第二列最大行盒数
//   RC：0 = M0–M5 齐且**至少一条候选**在 390 与 1280 都做到 K1＋K2＋K3＋K4
//      ／3 = M 全齐但没有一条候选做到四格同绿（＝这格不是改一条 CSS 就完，取舍要人拍板）
//      ／2 = M1–M5 任一不过 ⇒ 尺子没牙或注入没落地，读数作废
//
// 🔴 `--postfix` 档（轮 277 改完产品代码之后复验用，另起一档不改上面那套判读）：
//      只读基线 C0（不注入任何候选、不做 M4/M5），390 与 1280 各判一次。
//      M2 在这一档**反向**：基线必须读到 **0 枚**一字一行格（读到 ≥1 枚 ⇒ 产品红，RC=3）；
//      其余判据（M0/M1/M3、K3 无横向溢出）一字未改。
//      为什么另起一档而不是复用原档：原档的 M2 要求"基线必须有 ≥1 枚压碎"，那是"夹具此刻确在被测状态"
//      的牙检——改好之后再跑原档会 RC=2（"读数作废"），把"修好了"误读成"仪器坏了"。两种成因动作相反，
//      所以分成两档各自写死。RC：0 = 两档 0 枚且无横向溢出／3 = 任一根格仍是一字一行／2 = M0/M1/M3 不过。
//      同档下 JSON 与图都换路径（--json / --shotdir / --prefix 由命令给），🔴 不覆盖改前那份读数。
//   天花板（写死）：① 注入样式量的是**候选的布局效应**，不是产品已出货的构建，改完必须重跑现役构建；
//      ② 夹具只这一张两列小表格，不外推到线上任意形状的表格；③ K1–K4 是行盒恒等式，不含目视好坏。
import { mkdirSync, writeFileSync, mkdtempSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const ROOT = "E:/AIC智能体迁移包";
const base = argv.base || "http://127.0.0.1:8277";
const cdpPort = argv.port || "9777";
const shotdir = argv.shotdir || path.join(ROOT, "输出/_scratch/r277_cand");
const jsonOut = argv.json || path.join(ROOT, "输出/_scratch/r277_fix_candidates.json");
const prefix = argv.prefix || "r277c";
const POSTFIX = "postfix" in argv;
const SENTINEL = "KDD Cup 99";
const TEXT = "用一句话说明图神经网络在异常检测里最常用的一个公开数据集是什么，不要展开。";

const P = ".report-prose ";
const CAND = [
  { id: "C0", css: "", target: null, note: "基线＝产品现役 CSS，不注入" },
  { id: "C1", css: `${P}table{table-layout:fixed;width:100%}${P}th:first-child,${P}td:first-child{width:6em}`,
    target: "layout", want: v => v === "fixed", note: "定宽 6em（轮 276 J3 注入过的那条，收窄作用域）" },
  { id: "C2", css: `${P}table{table-layout:fixed;width:100%}${P}th:first-child,${P}td:first-child{width:7em}`,
    target: "layout", want: v => v === "fixed", note: "定宽 7em（比首列最长内容略宽）" },
  { id: "C3", css: `${P}th:first-child,${P}td:first-child{min-width:max-content}`,
    target: "minWidth", want: (v, b) => v !== b, note: "首列 min-width:max-content（不改 table-layout）" },
  { id: "C4", css: `${P}th:first-child,${P}td:first-child{white-space:nowrap}`,
    target: "whiteSpace", want: v => v === "nowrap", note: "首列 white-space:nowrap" },
  { id: "C5", css: `${P}table{display:block;overflow-x:auto;max-width:100%}`,
    target: "display", want: v => v === "block", note: "整表装进可横滚块" },
  { id: "C6", css: `${P}table{width:max-content;max-width:100%}`,
    target: "tableW", want: (v, b) => Math.abs(v - b) > 1, note: "表宽按内容走 max-content" },
];

// ---- M0 纯字符串自检（必须在 spawn 之前）----
{
  const bad = [];
  if (!POSTFIX && CAND.length < 5) bad.push(`候选只有 ${CAND.length} 条（<5）`);
  if (new Set(CAND.map(c => c.id)).size !== CAND.length) bad.push("候选 id 重复");
  if (!/[一-龥]/.test(TEXT)) bad.push("夹具文本不含中文");
  if (!SENTINEL.includes("KDD")) bad.push("哨兵串写错");
  for (const c of CAND.slice(1)) {
    const sels = (c.css.match(/(^|[};])\s*([^{]+)\{/g) || []).map(x => x.replace(/^[};]\s*/, "").replace(/\{$/, "").trim());
    if (!sels.length) bad.push(`${c.id} 解析不出选择器`);
    for (const s of sels) if (!s.includes(".report-prose")) bad.push(`${c.id} 选择器越界（不含 .report-prose）：${s}`);
  }
  if (bad.length) { console.log(`判读：M0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log(`✓ M0 纯字符串自检（候选 ${CAND.length} 条，作用域全部限定 .report-prose，在 spawn 之前）`);
}

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
mkdirSync(shotdir, { recursive: true });
const profile = mkdtempSync(path.join(tmpdir(), "r277cand-"));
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
  const t = el.querySelector("table");
  if (!t) return { found: true, hasTable: false, bubble: (el.innerText || "").slice(0, 160) };
  const cells = [];
  Array.from(t.querySelectorAll("tr")).forEach((tr, ri) =>
    Array.from(tr.querySelectorAll("th,td")).forEach((c, ci) => {
      const rg = document.createRange(); rg.selectNodeContents(c);
      const rects = Array.from(rg.getClientRects()).filter(x => x.height > 0 && x.width > 0);
      const cs = getComputedStyle(c);
      const txt = (c.innerText || "").replace(/\\s+/g, "");
      cells.push({ ri, ci, tag: c.tagName, txt, chars: txt.length, lines: rects.length,
                   w: Math.round(c.getBoundingClientRect().width * 10) / 10,
                   crushed: rects.length === txt.length && txt.length > 1,
                   whiteSpace: cs.whiteSpace, minWidth: cs.minWidth });
    }));
  const cs = getComputedStyle(t);
  return { found: true, hasTable: true,
           tableW: Math.round(t.getBoundingClientRect().width * 10) / 10,
           tableScrollW: t.scrollWidth, tableClientW: t.clientWidth,
           layout: cs.tableLayout, display: cs.display, overflowX: cs.overflowX, width: cs.width,
           cells, scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth };
})()`;

const stat = m => {
  const crushed = m.cells.filter(c => c.crushed).map(c => `${c.tag}[r${c.ri}c${c.ci}]「${c.txt}」=${c.lines}行`);
  const head0 = m.cells.find(c => c.ri === 0 && c.ci === 0) || null;
  const head1 = m.cells.find(c => c.ri === 0 && c.ci === 1) || null;
  return {
    crushed, crushedN: crushed.length,
    k1: !!head0 && !head0.crushed,
    k2: crushed.length === 0,
    k3: m.scrollW <= m.innerW + 1,
    k4: !m.cells.some(c => c.ci === 1 && c.crushed),
    head0, head1,
    innerScroll: m.tableScrollW > m.tableClientW + 1,
    col2MaxLines: Math.max(0, ...m.cells.filter(c => c.ci === 1).map(c => c.lines)),
    firstColW: (head0 && head0.w),
  };
};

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
  if (first && first.found && first.hasTable && !busy) break;
}
check("M1 交付气泡含 <table>（表格经产品清洗链出过货）", !!first && first.found && first.hasTable,
  first ? JSON.stringify({ found: first.found, hasTable: first.hasTable, rowCount: first.rowCount }).slice(0, 200) : "没读到");
if (!(first && first.found && first.hasTable)) {
  const diag = await ev(`JSON.stringify({ tables: document.querySelectorAll("table").length,
    busy: !!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止") })`);
  note(`  诊断（M1 失败时）：${diag}`);
  console.log("判读：M1 不过 ⇒ RC=2（表格没在现役构建上渲出来，本尺无从量候选）");
  edge.kill(); process.exit(2);
}
note(`  夹具表格里共 ${first.cells.length} 个格：${first.cells.map(c => `${c.txt}(${c.chars}字/${c.lines}行)`).join("、")}`);

const results = {};
const postBad = [];
// M4 的落地证明：CSSOM 里每条规则都要①声明非空（不-support 的声明会在解析时被丢掉）②选择器在当前文档命中 ≥1 个元素。
const LANDING = `(() => {
  const s = document.getElementById("r277cand");
  if (!s || !s.sheet) return { ok: false, why: "style 元素或它的 sheet 不在文档里", rules: 0 };
  const rules = Array.from(s.sheet.cssRules).map(r => ({ sel: r.selectorText || "", decl: r.style ? r.style.cssText : "" }));
  const hits = rules.map(r => ({ sel: r.sel, decl: r.decl,
    n: (() => { try { return document.querySelectorAll(r.sel).length; } catch { return -1; } })() }));
  const empty = hits.filter(h => !h.decl).map(h => h.sel);
  const unhit = hits.filter(h => h.n < 1).map(h => h.sel);
  return { ok: rules.length > 0 && empty.length === 0 && unhit.length === 0, rules: rules.length, empty, unhit, hits };
})()`;
for (const W of [390, 1280]) {
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: W === 390 ? 900 : 1400, deviceScaleFactor: 1, mobile: false });
  await sleep(900);
  results[W] = {};
  let baseline = null;
  for (const c of (POSTFIX ? CAND.slice(0, 1) : CAND)) {
    const propOf = x => (c.target === "tableW" ? x.tableW : c.target === "layout" ? x.layout
      : c.target === "display" ? x.display
      : c.target === "whiteSpace" ? (x.cells.find(k => k.ci === 0) || {}).whiteSpace
      : (x.cells.find(k => k.ci === 0) || {}).minWidth);
    let was = null;
    if (c.css) {
      await ev(`(() => { const s = document.createElement("style"); s.id = "r277cand"; s.textContent = ${JSON.stringify(c.css)};
        document.head.appendChild(s); return !!document.getElementById("r277cand"); })()`);
      await sleep(600);
    }
    const m = await ev(MEASURE);
    const st = stat(m);
    if (!c.css) {
      baseline = m;
      results[W][c.id] = { m, st, applied: true, removed: null };
      note(`  C0@${W}｜基线（产品现役 CSS）｜${st.crushedN} 枚一字一行[${st.crushed.join("；")}]`
        + `｜表宽=${m.tableW}｜首列宽=${st.firstColW}｜页面横溢=${st.k3 ? "无" : "有"}`);
      // M2 尺子有牙·负向（原档：基线必须压碎 ≥1 枚）／M2' 改后复验档（必须 0 枚，两档各判）
      if (!POSTFIX && W === 390) {
        check("M2 尺子有牙：基线在 390 档读到 ≥1 枚一字一行格（夹具此刻确在被测状态）", st.crushedN >= 1,
          `crushed=${st.crushedN}｜${st.crushed.join("；")}`);
        if (st.crushedN < 1) { console.log("判读：M2 不过 ⇒ RC=2（基线和候选读成同一个数 ⇒ 这把尺没分辨力，候选读数全作废）"); edge.kill(); process.exit(2); }
      }
      if (POSTFIX) {
        const ok = st.crushedN === 0 && st.k3;
        if (!ok) postBad.push(`${W} 档：${st.crushedN} 枚一字一行[${st.crushed.join("；")}]｜横溢=${st.k3 ? "无" : "有"}`);
        note(`  M2'/K3' 改后复验 @${W}｜压碎 ${st.crushedN} 枚｜页面无横向溢出=${st.k3}｜${ok ? "两格都过" : "🔴 产品仍红（记 RC=3，不是仪器坏了）"}`);
      }
      if (W === 390) {
        check("M3 同屏正对照：第二列表头「内容」2 字但行盒数==1", !!st.head1 && st.head1.lines === 1 && st.head1.chars === 2,
          JSON.stringify(st.head1));
        if (!(st.head1 && st.head1.lines === 1 && st.head1.chars === 2)) {
          console.log("判读：M3 不过 ⇒ RC=2（正对照与读数同形）"); edge.kill(); process.exit(2);
        }
      }
    } else {
      const got = propOf(m); was = propOf(baseline);
      const moved = c.want(got, was);
      const land = await ev(LANDING);
      // M4 注入落地：CSSOM 每条规则声明非空 + 选择器在当前文档命中（不靠"布局变没变"当证据）
      check(`M4 ${c.id}@${W} 注入落地（CSSOM ${land.rules} 条规则，声明全非空且选择器全命中）`,
        land.ok === true, JSON.stringify({ empty: land.empty, unhit: land.unhit, why: land.why }).slice(0, 200));
      if (!(land && land.ok === true)) { console.log(`判读：M4 不过 ⇒ RC=2（${c.id} 的样式没落到被测文档，读数作废）`); edge.kill(); process.exit(2); }
      note(`  ${c.id}@${W}｜${c.note}｜K1 首列表头=${st.k1}｜K2 全格无一字一行=${st.k2}｜K3 页面不横溢=${st.k3}`
        + `｜K4 第二列不压碎=${st.k4}｜表宽=${m.tableW}｜首列宽=${st.firstColW}｜表内横滚=${st.innerScroll}`
        + `｜第二列最大行盒=${st.col2MaxLines}｜${st.crushedN} 枚压碎[${st.crushed.join("；")}]`
        + `｜${c.target} 这一维动没动=${moved ? "动" : "没动（声明已解析且命中，只是这一维不跟着变）"}`);
      results[W][c.id] = { m, st, land, moved, removed: null };
    }
    // 🔴 截图必须在**候选样式还挂着**的时候拍（撤完再拍，每张都是基线态，图就没有对比价值了）
    const name = `${prefix}_${c.id}_${W}`;
    const { data } = await send("Page.captureScreenshot", { format: "png" });
    writeFileSync(path.join(shotdir, `${name}.png`), Buffer.from(data, "base64"));
    results[W][c.id].png = path.join(shotdir, `${name}.png`);
    if (c.css) {
      await ev(`(() => { const s = document.getElementById("r277cand"); if (s) s.remove(); return !document.getElementById("r277cand"); })()`);
      await sleep(500);
      const back = propOf(await ev(MEASURE));
      const removed = c.target === "tableW" ? Math.abs(back - was) <= 1 : String(back) === String(was);
      check(`M5 ${c.id}@${W} 撤销后回到基线（${c.target}=${JSON.stringify(back)}）`, removed);
      if (!removed) { console.log(`判读：M5 不过 ⇒ RC=2（${c.id} 撤不干净，后续候选读数互相污染）`); edge.kill(); process.exit(2); }
      results[W][c.id].removed = removed;
    }
  }
  results[W].baselineTableW = baseline.tableW;
}

const winners = [];
if (!POSTFIX) {
  note("=== 逐候选四格汇总（390 与 1280 各判，🔴 不相加不合并）===");
  for (const c of CAND.slice(1)) {
    const per = [390, 1280].map(W => {
      const st = results[W][c.id].st;
      return { W, all: st.k1 && st.k2 && st.k3 && st.k4, k: [st.k1, st.k2, st.k3, st.k4], innerScroll: st.innerScroll };
    });
    const ok = per.every(p => p.all);
    note(`  ${c.id}｜${c.note}｜390 ${per[0].k.map(x => (x ? "✓" : "✗")).join("")}｜1280 ${per[1].k.map(x => (x ? "✓" : "✗")).join("")}`
      + `｜两档全绿=${ok ? "是" : "否"}｜表内横滚 390=${per[0].innerScroll}`);
    if (ok) winners.push({ id: c.id, css: c.css, innerScroll: per[0].innerScroll, note: c.note });
  }
}

writeFileSync(jsonOut, JSON.stringify(POSTFIX ? { postfix: true, base, SENTINEL, results, postBad }
  : { base, SENTINEL, cand: CAND.map(c => c.id), results, winners }, null, 2), "utf-8");
note(`原始读数已落 ${jsonOut}（逐格行盒、宽度、图路径都在里面）`);

edge.kill();
if (fails.length) { console.log(`判读：${fails.length} 条自证不过 ⇒ 读数作废（RC=2）：${fails.join("；")}`); process.exit(2); }
if (POSTFIX) {
  if (postBad.length) { console.log(`判读：改后复验仍红 ⇒ RC=3（产品没修好）：${postBad.join("｜")}`); process.exit(3); }
  console.log("判读：改后复验 M0/M1/M2'/M3/K3' 齐过，390 与 1280 两档逐格 0 枚一字一行 ⇒ RC=0（条 36 这一格改后合格）");
  process.exit(0);
}
if (winners.length) {
  console.log(`判读：${winners.length} 条候选两档四格全绿 ⇒ RC=0｜候选 ${winners.map(w => `${w.id}${w.innerScroll ? "(带表内横滚)" : ""}`).join("、")}`);
  process.exit(0);
}
console.log("判读：自证齐但无一条候选两档四格全绿 ⇒ RC=3（这格不是改一条 CSS 就完，取舍要人拍板）");
process.exit(3);
