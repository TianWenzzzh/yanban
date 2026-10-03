// 轮 278 S1 第二支（先量后改）：轮 277 的定宽布局把**长不可断串**困在窄单元格里撑破格边（r278 run2 量到
// RC=3：表#3（5 列）在 390 与 1280 各 1 枚 B2 撑破，AUTO 臂同格 0 枚 ⇒ 归因到本轮修法）。
// 这一支不修产品，只把候选修法逐条量一遍，拿实测命中率决定改哪一条。
//
// 两档基线（不是候选）：
//   BASE ＝ 不注入 ＝ 产品现役（定宽＋首列 6em）；它必须复现 run2 的坏（5 列表 B2 撑破 ≥1 枚，两档各一次）。
//   AUTO ＝ 反推轮 277 之前的状态；它是"0 枚撑破"可达到的**正向对照**（run2 实测 0）。
//   🔴 两条牙都在同一趟里现读：BASE 读到 0 枚 ⇒ 夹具此刻不在被测状态 ⇒ RC=2（不把"没量到"读成"已经好了"）；
//      AUTO 读到 ≥1 枚 ⇒ "0"这个目标不可达 ⇒ RC=2。
//
// 预登记判据（跑之前写死，跑完不改口）
//   N0 纯字符串自检在 spawn 之前：候选 id 唯一、每条 CSS 的每个选择器都含 .report-prose、哨兵含 KDD。
//   N1 认路：4 张表、列数现读 == {2,3,4,5}（表达式沿用 run2 修好的：文档顺序第一个 tr 的单元格数）。
//   N2 牙（上面两条基线各一颗）。
//   N3 注入落地（CSSOM：规则数 ≥1、每条声明非空、每条选择器命中 ≥1）——🔴 不用"布局变没变"当落地证据。
//   N4 撤得干净：删掉 <style> 后 table-layout 回读必须是 fixed（否则下一条候选的读数被污染）。
//   逐候选四格（390 与 1280 各算，🔴 不相加、不并成一句"接住率"）：
//     WK1 5 列表 B2 撑破 == 0（这就是要修的那一格）
//     WK2 5 列表 B1 一字一行枚数 ≤ 同档 AUTO 臂的枚数（不许比"没有定宽"更坏；两臂同坏是既有问题，另记）
//     WK3 B3 表宽超容器 与 B4 页面横溢 都不新增（相对 BASE 现役：BASE 两档都是 否 ⇒ 候选必须还是 否）
//     WK4 2 列对照表 B1 == 0（🔴 不许把轮 277 已经修好的那一格又弄坏——这条是本轮修法自己的回归牙）
//   RC：0 = ≥1 条候选两档四格全绿／3 = 一条都没有（取舍要人拍板，本轮不动产品代码）／2 = N1–N4 任一不过。
//   天花板（写死）：① 列数与长串都是**夹具造的**，线上此刻 5 张表全是 2 列（轮 276 cols_hist）⇒ 本尺答的是
//      "若来了宽表会怎样"；② WK1–WK4 全是恒等式与溢出读数，不含目视好坏（改完仍要亲眼看图）；
//      ③ 只量本地夹具，线上那一屏没量过。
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
const cdpPort = argv.port || "9779";
const shotdir = argv.shotdir || path.join(ROOT, "输出/_scratch/r278_wide_cand");
const jsonOut = argv.json || path.join(ROOT, "输出/_scratch/r278_wide_candidates.json");
const prefix = argv.prefix || "r278wc";
const SENTINEL = "KDD Cup 99";
const TEXT = "用一句话说明图神经网络在异常检测里最常用的一个公开数据集是什么，不要展开。";
const P = ".report-prose ";

const ARMS = [
  { id: "BASE", css: "", note: "产品现役（定宽＋首列 6em），不注入" },
  { id: "AUTO", css: `${P}table{table-layout:auto !important;width:auto !important}`
    + `${P}th:first-child,${P}td:first-child{width:auto !important}`, note: "正向对照：反推轮 277 之前" },
  { id: "W1", css: `${P}th,${P}td{overflow-wrap:anywhere}`,
    note: "格内允许在任意处断行（只加 overflow-wrap，不动定宽）" },
  { id: "W2", css: `${P}th,${P}td{word-break:break-all}`,
    note: "粗一档：强制按字符断（连正常词也断）" },
  { id: "W3", css: `${P}table:has(td:nth-child(5)){table-layout:auto;width:auto}`,
    note: "只把**宽表**（≥5 列）退回 auto，两列/三列/四列仍定宽" },
  { id: "W4", css: `${P}table:has(td:nth-child(5)){display:block;overflow-x:auto;max-width:100%}`,
    note: "宽表装进可横滚块（定宽留着，靠容器吸收宽度）" },
  // 🔴 W5/W6 是 run1 判 RC=3 之后**追加**的两条（判据 WK1–WK4 一字未改，坏档 r278_s2_wide_candidates.log 留着）：
  //    run1 的读数是「BASE 与 AUTO 在两格上方向相反」（BASE 有 B2 撑破、AUTO 有 B3 超容器），
  //    所以单改一维必然踩另一维 ⇒ 追加两条"两维一起改"的候选来问：有没有一条能同时把 B2 与 B3 都压成 0。
  { id: "W5", css: `${P}table:has(td:nth-child(5)){table-layout:auto;width:100%}`
    + `${P}table:has(td:nth-child(5)) th:first-child,${P}table:has(td:nth-child(5)) td:first-child{width:auto}`,
    note: "宽表退回 auto 布局但宽度仍钉 100%（去掉首列 6em）" },
  { id: "W6", css: `${P}th,${P}td{overflow-wrap:anywhere}`
    + `${P}table:has(td:nth-child(5)){table-layout:auto;width:100%}`
    + `${P}table:has(td:nth-child(5)) th:first-child,${P}table:has(td:nth-child(5)) td:first-child{width:auto}`,
    note: "W5 ＋ 格内允许任意断行（长串可断 ⇒ auto 布局不再被 min-content 顶宽）" },
];

{
  const bad = [];
  if (new Set(ARMS.map(a => a.id)).size !== ARMS.length) bad.push("臂 id 重复");
  if (!SENTINEL.includes("KDD")) bad.push("哨兵串写错");
  for (const a of ARMS.filter(x => x.css)) {
    const sels = (a.css.match(/(^|[};])\s*([^{]+)\{/g) || []).map(x => x.replace(/^[};]\s*/, "").replace(/\{$/, "").trim());
    if (!sels.length) bad.push(`${a.id} 解析不出选择器`);
    for (const s of sels) if (!s.includes(".report-prose")) bad.push(`${a.id} 选择器越界：${s}`);
  }
  if (bad.length) { console.log(`判读：N0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log(`✓ N0 纯字符串自检（${ARMS.length} 臂含 2 条基线，作用域全限定 .report-prose，在 spawn 之前）`);
}

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }
const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
mkdirSync(shotdir, { recursive: true });
const profile = mkdtempSync(path.join(tmpdir(), "r278wc-"));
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
const ws = new WebSocket(list.find(t => t.type === "page").webSocketDebuggerUrl);
let id = 0; const pending = new Map();
const send = (method, params = {}) => new Promise((res, rej) => {
  const mid = ++id; pending.set(mid, { res, rej }); ws.send(JSON.stringify({ id: mid, method, params }));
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
                     crushed: rects.length === txt.length && txt.length > 1,
                     over: c.scrollWidth > c.clientWidth + 1, scrollW: c.scrollWidth, clientW: c.clientWidth });
      }));
    const fr = t.querySelector("tr");
    return { ti, cols: fr ? fr.querySelectorAll("th,td").length : 0,
             tableW: Math.round(t.getBoundingClientRect().width * 10) / 10,
             hostW: t.parentElement ? t.parentElement.clientWidth : null,
             layout: getComputedStyle(t).tableLayout, cells };
  });
  return { found: true, nTables: ts.length, tables,
           scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth };
})()`;

const LANDING = `(() => {
  const s = document.getElementById("r278wc");
  if (!s || !s.sheet) return { ok: false, why: "style 或它的 sheet 不在文档里", rules: 0 };
  const rules = Array.from(s.sheet.cssRules).map(r => ({ sel: r.selectorText || "", decl: r.style ? r.style.cssText : "" }));
  const empty = rules.filter(r => !r.decl).map(r => r.sel);
  const unhit = rules.filter(r => { try { return document.querySelectorAll(r.sel).length < 1; } catch { return true; } }).map(r => r.sel);
  return { ok: rules.length > 0 && empty.length === 0 && unhit.length === 0, rules: rules.length, empty, unhit };
})()`;

const sum = m => {
  const per = {};
  for (const t of m.tables) {
    per[t.cols] = {
      b1: t.cells.filter(c => c.crushed).length,
      b1list: t.cells.filter(c => c.crushed).map(c => `${c.tag}[r${c.ri}c${c.ci}]「${c.txt}」=${c.lines}行`),
      b2: t.cells.filter(c => c.over).length,
      b2list: t.cells.filter(c => c.over).map(c => `${c.tag}[r${c.ri}c${c.ci}]「${c.txt.slice(0, 20)}」${c.scrollW}/${c.clientW}`),
      b3: t.hostW != null && t.tableW > t.hostW + 1, b4: m.scrollW > m.innerW + 1,
      tableW: t.tableW, hostW: t.hostW, layout: t.layout,
    };
  }
  return per;
};

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：本地应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }
const typed = await ev(`(() => {
  const btn = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (!btn) return { err: "没有发送按钮" };
  const wasDisabled = btn.disabled;
  let host = btn.parentElement, box = null;
  for (let up = 0; up < 5 && host && !box; up++, host = host.parentElement) box = host.querySelector("input,textarea");
  if (!box) return { err: "发送按钮附近 5 层内没有输入控件" };
  box.focus();
  const proto = box.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(box, ${JSON.stringify(TEXT)});
  box.dispatchEvent(new Event("input", { bubbles: true }));
  return { value: box.value, wasDisabled, nowDisabled: btn.disabled }; })()`);
await sleep(250);
if (!(typed && !typed.err && typed.value === TEXT && typed.wasDisabled === true && typed.nowDisabled === false)) {
  console.log(`判读：R0 不过 ⇒ RC=2（交互通道没接上）｜${JSON.stringify(typed)}`); edge.kill(); process.exit(2);
}
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return !!b; })()`);
let first = null;
for (let i = 0; i < 40; i++) {
  await sleep(1000);
  first = await ev(MEASURE);
  const busy = await ev(`!!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (first && first.found && first.nTables >= 1 && !busy) break;
}
const colsNow = first && first.found ? first.tables.map(t => t.cols).sort((a, b) => a - b) : [];
check("N1 恰好 4 张表且列数现读 == 2/3/4/5", !!first && first.found && first.nTables === 4
  && JSON.stringify(colsNow) === JSON.stringify([2, 3, 4, 5]), `nTables=${first && first.nTables}｜列数=${JSON.stringify(colsNow)}`);
if (!(first && first.found && first.nTables === 4)) { console.log("判读：N1 不过 ⇒ RC=2"); edge.kill(); process.exit(2); }

const R = {};
for (const W of [390, 1280]) {
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: W === 390 ? 1600 : 1400, deviceScaleFactor: 1, mobile: false });
  await sleep(900);
  R[W] = {};
  for (const a of ARMS) {
    if (a.css) {
      await ev(`(() => { const s = document.createElement("style"); s.id = "r278wc"; s.textContent = ${JSON.stringify(a.css)};
        document.head.appendChild(s); return !!document.getElementById("r278wc"); })()`);
      await sleep(650);
      const land = await ev(LANDING);
      check(`N3 ${a.id}@${W} 注入落地（CSSOM ${land.rules} 条，声明全非空且选择器全命中）`, land.ok === true,
        JSON.stringify({ empty: land.empty, unhit: land.unhit, why: land.why }).slice(0, 200));
      if (!land.ok) { console.log(`判读：N3 不过 ⇒ RC=2（${a.id} 的样式没落到被测文档）`); edge.kill(); process.exit(2); }
    }
    const m = await ev(MEASURE);
    R[W][a.id] = sum(m);
    const w5 = R[W][a.id][5] || {}, w2 = R[W][a.id][2] || {};
    note(`  ${a.id}@${W}｜5 列表：B1 一字一行=${w5.b1}[${w5.b1list.join("；")}]｜B2 撑破=${w5.b2}[${w5.b2list.join("；")}]`
      + `｜B3 超容器=${w5.b3 ? "是" : "否"}（表 ${w5.tableW}／宿主 ${w5.hostW}）｜B4 页面横溢=${w5.b4 ? "是" : "否"}`
      + `｜2 列对照表 B1=${w2.b1}｜4 列表 B1=${(R[W][a.id][4] || {}).b1}`);
    if (a.css) {
      await ev(`(() => { const s = document.getElementById("r278wc"); if (s) s.remove(); return !document.getElementById("r278wc"); })()`);
      await sleep(600);
      const back = await ev(`getComputedStyle(document.querySelector(".report-prose table")).tableLayout`);
      check(`N4 ${a.id}@${W} 撤得干净（table-layout 回读 fixed）`, back === "fixed", `回读 ${back}`);
      if (back !== "fixed") { console.log("判读：N4 不过 ⇒ RC=2（读数会被污染）"); edge.kill(); process.exit(2); }
    }
    if (a.id === "W1") {
      const { data } = await send("Page.captureScreenshot", { format: "png" });
      writeFileSync(path.join(shotdir, `${prefix}_${a.id}_${W}.png`), Buffer.from(data, "base64"));
    }
  }
}
check("N2a 牙·负向：BASE（现役）在 5 列表上两档都读到 ≥1 枚撑破（夹具此刻确在被测状态）",
  [390, 1280].every(W => (R[W].BASE[5] || {}).b2 >= 1),
  [390, 1280].map(W => `${W}档=${(R[W].BASE[5] || {}).b2}`).join("｜"));
check("N2b 牙·正向：AUTO（反推改前）在 5 列表上两档都读到 0 枚撑破（「0」这个目标可达）",
  [390, 1280].every(W => (R[W].AUTO[5] || {}).b2 === 0),
  [390, 1280].map(W => `${W}档=${(R[W].AUTO[5] || {}).b2}`).join("｜"));
if (fails.length) { console.log(`判读：N 判据有 ${fails.length} 条没过 ⇒ RC=2｜${fails.join("；")}`); edge.kill(); process.exit(2); }

const winners = [];
for (const a of ARMS.filter(x => !["BASE", "AUTO"].includes(x.id))) {
  const cells = [390, 1280].map(W => {
    const c = R[W][a.id][5] || {}, b = R[W].AUTO[5] || {}, base5 = R[W].BASE[5] || {}, c2 = R[W][a.id][2] || {};
    const wk1 = c.b2 === 0, wk2 = c.b1 <= b.b1, wk3 = !c.b3 && !c.b4 && !base5.b3, wk4 = c2.b1 === 0;
    note(`  ${a.id}@${W}｜WK1 撑破==0=${wk1}｜WK2 B1 ${c.b1} ≤ AUTO ${b.b1}=${wk2}`
      + `｜WK3 不新增溢出=${wk3}｜WK4 2 列对照仍 0 枚=${wk4}`);
    return wk1 && wk2 && wk3 && wk4;
  });
  if (cells.every(Boolean)) winners.push(a.id);
}
writeFileSync(jsonOut, JSON.stringify({ base, SENTINEL, results: R, winners }, null, 1));
note(`原始读数已落 ${jsonOut}`);
if (winners.length) {
  console.log(`判读：${winners.length} 条候选两档四格全绿 ⇒ RC=0｜候选 ${winners.join("、")}`);
  edge.kill(); process.exit(0);
}
console.log("判读：没有一条候选两档四格全绿 ⇒ RC=3（取舍要人拍板，本轮不动产品代码）");
edge.kill(); process.exit(3);
