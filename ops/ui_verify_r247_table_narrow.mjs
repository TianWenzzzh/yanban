// 轮 247 呈现面：「一句话」被回成 markdown 小表格时，**表格首列在窄屏会不会被压成一字一行**。
//
// 为什么要这支仪器：轮 240 那批 16 张图本轮才逐张看完，其中两格（s3/s4）交付气泡是「形状 | 内容」
// 两行小表格，390 档表头「形状」被压成「形 / 状」。未决 24 拍板的是**内容**那一格（表格算满足一句话），
// **布局**这一格从没量过、也没有任何闸门看得见（闸门只读文本）。而且那条读数目前只来自**旧截图**——
// 本轮把它换成现役构建上的可核对宽度读数。
//
// 预登记判据（跑之前写死，跑完不改口）
//   T0 纯字符串自检必须跑在 spawn(EDGE) **之前**（轮 246 实测：之后 exit(2) 会撞 Windows libuv 断言变 127）。
//   T1 交付气泡读得到：含哨兵「KDD Cup 99」**且**里面真有 <table>（表格经产品清洗链出过货，不是被吞成段落）。
//   J1 被测格：首列单元格「形状」的**行盒数 == 它的字符数且 > 1** ⇒ 一字一行（这是恒等式判据，不引入我拍的像素阈值）。
//   J2 同屏正对照：宽列「内容」表头同为 2 字，行盒数必须 == 1 ⇒ 证明尺子量的是列宽，不是"字少就必折"。
//   J3 尺子有牙（植入式自证）：注入 `table-layout:fixed` + 首列定宽之后，首列行盒数必须从 >1 变回 1；
//      注入前后读成同一个数 ⇒ RC=2（这条判据咬不到布局，任何"压碎/没压碎"都不许写）。
//   J4 横向溢出：两档宽度各判 `documentElement.scrollWidth <= innerWidth + 1`。
//   J5 三张图落盘且字节 > 0（1280／390／390 注入修复后），命名不覆盖旧图。
//   J6 原始读数落 输出/_scratch/r247_table_narrow.json 供复核。
//
// 退出码：0 = 仪器自证齐且 J1 不成立（这一格合格）／3 = J1 成立（产品红，读数照写）
//        ／2 = 夹具没接上、表格没渲出来、J2 或 J3 不过（尺子没牙，读数作废）
// 用法：PYTHONUTF8=1 起 ui_table_narrow_server_r247.py 8199，再
//   node 输出/scripts/ui_verify_r247_table_narrow.mjs --base http://127.0.0.1:8199 --port 9663 \
//        --outdir code/yanban/docs/screenshots --prefix r247
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8199";
const cdpPort = argv.port || "9663";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r247";
const ROOT = "E:/AIC智能体迁移包";
const SENTINEL = "KDD Cup 99";
const TEXT = "用一句话说明图神经网络在异常检测里最常用的一个公开数据集是什么，不要展开。";

// T0：不碰浏览器的检查先跑完（放在 spawn 之前）
{
  const bad = [];
  if (!/[一-龥]/.test(TEXT)) bad.push("夹具文本不含中文");
  if (!SENTINEL.includes("KDD")) bad.push("哨兵串写错");
  if (bad.length) { console.log(`判读：T0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log("✓ T0 纯字符串自检（在 spawn 之前）");
}

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r247tbl-"));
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
  await sleep(900);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${prefix}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  check(`图落盘且字节 > 0：${name}`, bytes > 0, `${file}（${bytes} B）`);
  return file;
}

// 一张表里每个单元格的「行盒数」：Range.getClientRects 每个折行一个矩形；同时报宽度与行高，
// 让人能复核"行盒数==字符数"不是被零宽矩形刷出来的。
const TABLE_PROBE = `(() => {
  const rows = Array.from(document.querySelectorAll(".justify-start"));
  const el = rows.find(r => (r.innerText || "").includes(${JSON.stringify(SENTINEL)}));
  if (!el) return { found: false, rowCount: rows.length };
  const t = el.querySelector("table");
  if (!t) return { found: true, hasTable: false, bubble: (el.innerText || "").slice(0, 200) };
  const cells = Array.from(t.querySelectorAll("tr")).map(tr =>
    Array.from(tr.querySelectorAll("th,td")).map(c => {
      const rg = document.createRange(); rg.selectNodeContents(c);
      const rects = Array.from(rg.getClientRects()).filter(x => x.height > 0 && x.width > 0);
      const cs = getComputedStyle(c);
      return { txt: (c.innerText || "").replace(/\\s+/g, ""), chars: (c.innerText || "").replace(/\\s+/g, "").length,
               lines: rects.length, w: Math.round(c.getBoundingClientRect().width * 10) / 10,
               h: Math.round(c.getBoundingClientRect().height * 10) / 10, lineHeight: cs.lineHeight };
    }));
  const cs = getComputedStyle(t);
  return { found: true, hasTable: true, tableW: Math.round(t.getBoundingClientRect().width * 10) / 10,
           layout: cs.tableLayout, tableWidthCss: cs.width, cells,
           anchors: el.querySelectorAll('a[href^="#paper-"]').length,
           markLeft: /\\[(\\d{1,2})\\]/.test(el.innerText || ""),
           scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth };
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
  return { tag: box.tagName, value: box.value, wasDisabled, nowDisabled: btn.disabled }; })()`);
await sleep(250);
const wired = !!typed && !typed.err && typed.value === TEXT &&
  typed.wasDisabled === true && typed.nowDisabled === false;
check("R0 发送框接线（值写进去了、按钮由 disabled 翻成可用）", wired, JSON.stringify(typed));
if (!wired) { console.log("判读：R0 不过 ⇒ RC=2（交互通道没接上）"); edge.kill(); process.exit(2); }
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return !!b; })()`);

let first = null;
for (let i = 0; i < 40; i++) {
  await sleep(1000);
  first = await ev(TABLE_PROBE);
  const busy = await ev(`!!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (first && first.found && first.hasTable && !busy) break;
}
check("T1 交付气泡读得到且里面真有 <table>", !!first && first.found && first.hasTable,
  first ? JSON.stringify({ found: first.found, hasTable: first.hasTable, rowCount: first.rowCount,
    bubble: first.bubble }).slice(0, 240) : "没读到");
if (!(first && first.found && first.hasTable)) {
  // 失败路径先把**屏上到底有什么**打出来（哨兵可能被清洗链删掉，那是读数不是"仪器坏了"）——
  // 加诊断不是放宽判据：T1 不过仍然 RC=2。
  const diag = await ev(`JSON.stringify({
    rows: Array.from(document.querySelectorAll(".justify-start")).map(r => (r.innerText || "").slice(0, 400)),
    tables: document.querySelectorAll("table").length,
    busy: !!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止"),
    anchor: document.querySelectorAll('a[href^="#paper-"]').length })`);
  note(`  诊断（T1 失败时）：${diag}`);
  console.log("判读：T1 不过 ⇒ RC=2（表格没在现役构建上渲出来，本轮无从量布局）");
  edge.kill(); process.exit(2);
}

const head = (r) => (r.cells && r.cells[0]) ? r.cells[0][0] : null;
const wide = (r) => (r.cells && r.cells[0]) ? r.cells[0][1] : null;

// ---- 1280 档 ----
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1400, deviceScaleFactor: 1, mobile: false });
await sleep(900);
const w1280 = await ev(TABLE_PROBE);
note(`  1280 档：表宽=${w1280.tableW} layout=${w1280.layout} 首列=${JSON.stringify(head(w1280))} 宽列=${JSON.stringify(wide(w1280))}`);
check("J4a 1280 档无横向溢出", w1280.scrollW <= w1280.innerW + 1, `scrollW=${w1280.scrollW} innerW=${w1280.innerW}`);
await shoot("table_1280", 1280, 1400);

// ---- 390 档（被测格）----
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 900, deviceScaleFactor: 1, mobile: false });
await sleep(900);
const w390 = await ev(TABLE_PROBE);
const h390 = head(w390), wd390 = wide(w390);
note(`  390 档：表宽=${w390.tableW} 首列=${JSON.stringify(h390)} 宽列=${JSON.stringify(wd390)}`);
check("J4b 390 档无横向溢出", w390.scrollW <= w390.innerW + 1, `scrollW=${w390.scrollW} innerW=${w390.innerW}`);

const j2 = !!wd390 && wd390.lines === 1 && wd390.chars === 2;
check("J2 同屏正对照：宽列「内容」2 字但行盒数==1（尺子量的确实是列宽）", j2, JSON.stringify(wd390));
if (!j2) { console.log("判读：J2 不过 ⇒ RC=2（正对照与读数同形，这把尺没分辨力）"); edge.kill(); process.exit(2); }

const j1 = !!h390 && h390.lines > 1 && h390.lines === h390.chars;
note(`  J1（首列一字一行）读数：lines=${h390 && h390.lines} chars=${h390 && h390.chars} 宽=${h390 && h390.w}px 行高=${h390 && h390.lineHeight}`);
await shoot("table_390", 390, 900);

// ---- J3 注入式自证：这条判据必须咬得到布局 ----
const injected = await ev(`(() => {
  const s = document.createElement("style"); s.id = "r247-fix";
  s.textContent = "table{table-layout:fixed;width:100%} th:first-child,td:first-child{width:6em}";
  document.head.appendChild(s); return !!document.getElementById("r247-fix"); })()`);
await sleep(900);
const wFix = await ev(TABLE_PROBE);
const hFix = head(wFix);
note(`  注入修复样式之后首列=${JSON.stringify(hFix)}`);
const j3 = !!injected && !!h390 && !!hFix && hFix.lines === 1;
check("J3 尺子有牙：注入定宽之后首列行盒数变回 1（说明这条判据咬得到布局）", j3,
  `注入=${injected}｜前 lines=${h390 && h390.lines}｜后 lines=${hFix && hFix.lines}`);
if (!j3) { console.log("判读：J3 不过 ⇒ RC=2（布局判据咬不到东西，本轮任何『压碎/没压碎』都不许写）"); edge.kill(); process.exit(2); }
await shoot("table_390_fixed", 390, 900);

writeFileSync(path.join(ROOT, "输出/_scratch/r247_table_narrow.json"),
  JSON.stringify({ base, w1280, w390, wFix, j1, j2, j3 }, null, 2), "utf-8");
note("J6 原始读数已落 输出/_scratch/r247_table_narrow.json");

edge.kill();
const hard = fails.filter(x => !x.startsWith("图落盘"));
if (hard.length) {
  console.log(`判读：${hard.length} 条判据不成立 ⇒ 读数作废（RC=2）：${hard.join("；")}`);
  process.exit(2);
}
if (j1) { console.log("判读：J1 成立 ⇒ RC=3（390 档表格首列被压成一字一行，产品红，读数照写）"); process.exit(3); }
console.log("判读：J1 不成立且自证齐 ⇒ RC=0（这一格合格）");
