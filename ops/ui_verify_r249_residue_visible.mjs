// 轮 249 呈现面：删掉越界角标之后留下的**两型残迹**，读者在屏上看得见哪一型。
//
// 为什么要量它（轮 248 只到了字节层）：那轮〔实测〕删标记必留残迹、出厂两型——
//   A「空白+句读」（`…recall [3]。` → `…recall 。`）  B「连续空白」（`这篇 [4] 给了…` → `这篇  给了…`）
// 而 `grep -rn "white-space" webui/src` 零命中只说明**没显式声明**、按 CSS 默认应当折叠连续空白 ⇒ 那是〔推断〕。
// 未决 34 的处置①「认它合格」还剩几格代价，取决于这个折叠到底发不发生：A 型折叠后仍有「词 + 空格 + 句号」（看得见），
// B 型折叠后两格并成一格（看不见）。这条判据决定"要不要现在动手"，本轮只量，不动产品。
//
// 预登记判据（跑之前写死，跑完不改口）
//   V0 纯字符串自检跑在 spawn(EDGE) 之前（轮 246：之后 exit(2) 会撞 Windows libuv 断言变 127）。
//   V1 被测物在场（不过就 RC=2）：**交付正文**含哨兵；`textContent` 里连续空白 ≥1（B 型真出厂了）、
//      「非空白+空白+句号」≥1（A 型真出厂了）、越界标记 [3]/[4] 都不在、范围内 [1] 在且渲成 1 颗可点锚。
//   V2 尺子有牙（注入式自证，RC=2 若不过）：默认 CSS 下 `innerText` 的连续空白数 **少于** `textContent`；
//      注入 `white-space:pre-wrap` 之后必须**涨回等于** `textContent` 那个数——证明 innerText 报的是渲染面，
//      不是另一份字符串。两读相同 ⇒ 这把尺看不见折叠，任何「看得见/看不见」都不许写。
//   V3 读数（唯一二分）：默认 CSS 下 `innerText` 里连续空白 == 0 ⇒ B 型被折叠＝**读者看不见**（RC=0）；
//      > 0 ⇒ B 型留在渲染面＝**读者看得见**（RC=3，产品红，读数照写）。
//   V4 不复发：两档宽度 `scrollWidth <= innerWidth + 1`；A 型在默认渲染里仍占一个空格（两档都 >0）。
//   V5 三张图落盘且字节 > 0（1280／390／390 注入 pre-wrap 之后），命名 r249_* 不覆盖旧图。
//   V6 原始读数落 输出/_scratch/r249_residue_visible.json。
//
// 首跑记档（VIS_RC=2，`输出/_logs/r249_residue_visible.log`；夹具自检 `r249_fixture_check.log`）：
//   那一句「给我三格对照…不要反问。」被产品自己判成**反问轮**（`dialogue_manager.py:190`
//   `still_clarifying = compose_interview_reply(...) is not None and not wants_results(text)`）⇒ 检索一步都没走、
//   `papers=0`、库内 `kind=clarify`，三颗标记全当越界删掉（台账 `clean_deletions={'strip_dangling_citations': 9}`
//   ＝3 颗 × 3 字节，与轮 248 机制模型逐字同形）。**这不是产品缺陷，是夹具没接上**：V1 里"范围内 [1] 必须留着"
//   这一腿当时是空的 ⇒ 改的是**送进夹具的那句话**（现读 `interview_agent.WANTS_RESULTS`，并由
//   `输出/scripts/probe_r249_text_gate.py` 跑前判），判据一条没放宽。
//   同时补一把"交付正文尺"：气泡宿主里还躺着「上一版（按核对结果改写过）」折叠条（`Companion.tsx:809`），
//   它的 textContent 带着**未清洗的原始标记** ⇒ 整颗气泡一起数会把"标记已被删"读成假红、把"标记还在"读成假绿。
//   正解=按 `Companion.tsx:818` 那层 `div.rounded-2xl` 单独取交付正文，同时同屏打印整颗气泡的旧尺读数
//   （轮 238 那条"新旧两把尺同屏印"的口径）。
//
// 用法（起之前按端口确认它空着；用完按监听 PID 停，别用 `kill $!`）：
//   PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_residue_visible_server_r249.py 8207
//   node 输出/scripts/ui_verify_r249_residue_visible.mjs --base http://127.0.0.1:8207 --port 9669 \
//        --outdir code/yanban/docs/screenshots --prefix r249
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8207";
const cdpPort = argv.port || "9669";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r249";
const ROOT = "E:/AIC智能体迁移包";
const SENTINEL = "R249VISIBLE";
// 🔴 这句必须由**产品自己的路由函数**判成"要结果"（`interview_agent.wants_results`），否则走反问轮、
//    papers=0、三颗标记全当越界删（首跑就是这么红的，见文件头「首跑记档」）。判它的仪器：
//    输出/scripts/probe_r249_text_gate.py（TEXT_TEXTGATE_RC=0 才准起浏览器）。
const TEXT = "我在做图神经网络用于异常检测，先看看哪一篇最适合复现，直接给我几篇。";

{
  const bad = [];
  if (!/[一-龥]/.test(TEXT)) bad.push("夹具文本不含中文");
  if (!/^[A-Z0-9]+$/.test(SENTINEL)) bad.push("哨兵串写成含空格或标点，清洗链可能吞它");
  if (bad.length) { console.log(`判读：V0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log("✓ V0 纯字符串自检（在 spawn 之前）");
}

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r249vis-"));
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

// 同一颗气泡上取两种读法：textContent＝DOM 原字节；innerText＝按渲染折叠后的文本。
// 🔴 分子只取**交付正文那一层**（`Companion.tsx:818` 的 div.rounded-2xl）：包裹层里还有「上一版」折叠条
//    （`:809`，与正文是兄弟），它带的是**未清洗的原始标记**，整颗气泡一起数会把"标记已被删"读成假红。
//    第二跑抓到我自己的坑：`.justify-start` 的**直接子元素**只有包裹层 `min-w-0 max-w-[88%]`，正文是**孙层**，
//    而上一版写 `host.children` 找它、找不到就 `|| host` **静默回退** ⇒ 选择器错误被吞成"整颗气泡读数"，
//    又一枚 RC=2（`输出/_logs/r249_residue_visible_run2.log`）。现在不回退，取不到就报 bodyMissing，
//    并把「正文里折叠条数==0 ∧ 正文以哨兵开头」写成显式判据腿 V1a，让这类错误只能红在自己名下。
const PROBE = `(() => {
  const rows = Array.from(document.querySelectorAll(".justify-start"));
  const host = rows.find(r => (r.textContent || "").includes(${JSON.stringify(SENTINEL)}));
  if (!host) return { found: false, rowCount: rows.length };
  const body = host.querySelector("div.rounded-2xl");
  const clean = s => (s || "").replace(/\\u00a0/g, " ");
  const dbl = s => (s.match(/[ \\t]{2,}/g) || []).length;
  const spa = s => (s.match(/[^ \\t] +。/g) || []).length;
  const mk = s => (s.match(/\\[\\d{1,2}\\]/g) || []);
  const num = el => {
    const tc = clean(el.textContent), it = clean(el.innerText);
    return { dblTC: dbl(tc), dblIT: dbl(it), spaTC: spa(tc), spaIT: spa(it), marks: mk(tc),
             anchors: el.querySelectorAll('a[href^="#paper-"]').length, tc: tc.slice(0, 420), it: it.slice(0, 420) };
  };
  const out = { found: true, host: num(host),
    details: host.querySelectorAll("details").length,
    scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth };
  if (!body) { out.bodyMissing = true; return out; }
  out.body = num(body);
  out.bodyDetails = body.querySelectorAll("details").length;
  out.bodyStartsSentinel = clean(body.textContent).trimStart().startsWith(${JSON.stringify(SENTINEL)});
  out.wsCss = getComputedStyle(body).whiteSpace;
  return out;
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
check("V0b 发送框接线（值写进去了、按钮由 disabled 翻成可用）", wired, JSON.stringify(typed));
if (!wired) { console.log("判读：V0b 不过 ⇒ RC=2（交互通道没接上，读数是空的）"); edge.kill(); process.exit(2); }
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return !!b; })()`);

let r1280 = null;
for (let i = 0; i < 40; i++) {
  await sleep(1000);
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1400, deviceScaleFactor: 1, mobile: false });
  r1280 = await ev(PROBE);
  const busy = await ev(`!!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (r1280 && r1280.found && !busy) break;
}

// ---- V1 被测物在场（分子＝交付正文那一层，旧尺同屏申报）----
const B = x => (x && x.body) ? x.body : {};
const Hs = x => (x && x.host) ? x.host : {};
const b1280 = B(r1280);
const v1a = !!r1280 && !r1280.bodyMissing && r1280.bodyDetails === 0 && r1280.bodyStartsSentinel === true;
check("V1a 分子定位到「交付正文」那一层（取到 rounded-2xl、里面没有折叠条、正文以哨兵开头）", v1a,
  r1280 ? JSON.stringify({ bodyMissing: !!r1280.bodyMissing, bodyDetails: r1280.bodyDetails,
    startsSentinel: r1280.bodyStartsSentinel, hostDetails: r1280.details }) : "没读到");
const v1ok = v1a && !!r1280 && r1280.found && b1280.dblTC >= 1 && b1280.spaTC >= 1 &&
  b1280.anchors === 1 && !b1280.marks.includes("[3]") && !b1280.marks.includes("[4]") &&
  b1280.marks.includes("[1]");
note(`  旧尺（整颗气泡，含「上一版」折叠条；只申报不作判据）：dblTC=${Hs(r1280).dblTC} marks=${JSON.stringify(Hs(r1280).marks)} anchors=${Hs(r1280).anchors}｜折叠条数=${r1280 ? r1280.details : "无"}`);
check("V1 被测物在场（交付正文里 B 型连续空白与 A 型空白+句号都在，[3]/[4] 已被删、[1] 留着且可点）",
  v1ok, r1280 ? JSON.stringify({ found: r1280.found, dblTC: b1280.dblTC, spaTC: b1280.spaTC,
    marks: b1280.marks, anchors: b1280.anchors, ws: r1280.wsCss }) : "没读到");
if (!v1ok) {
  note(`  诊断（V1 失败时）交付正文：${b1280.tc ? JSON.stringify(b1280.tc.slice(0, 300)) : "无"}`);
  console.log("判读：V1 不过 ⇒ RC=2（两型残迹没同时在交付正文里，本轮无从量可见性，不写任何结论）");
  edge.kill(); process.exit(2);
}
check("V4a 1280 档无横向溢出", r1280.scrollW <= r1280.innerW + 1, `scrollW=${r1280.scrollW} innerW=${r1280.innerW}`);
await shoot("residue_1280", 1280, 1400);

await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 900, deviceScaleFactor: 1, mobile: false });
await sleep(900);
const r390 = await ev(PROBE);
const b390 = B(r390);
note(`  390 档（交付正文）：dbl(textContent)=${b390.dblTC} dbl(innerText)=${b390.dblIT}｜A 型 spaTC=${b390.spaTC} spaIT=${b390.spaIT}`);
check("V4b 390 档无横向溢出", r390.scrollW <= r390.innerW + 1, `scrollW=${r390.scrollW} innerW=${r390.innerW}`);
check("V4c A 型在默认渲染里仍占一个空格（两档 spaIT 都 > 0）",
  b1280.spaIT > 0 && b390.spaIT > 0, `1280 spaIT=${b1280.spaIT}｜390 spaIT=${b390.spaIT}`);
await shoot("residue_390", 390, 900);

// ---- V2 注入式自证：innerText 报的必须是渲染面 ----
const collapsedNow = b1280.dblIT < b1280.dblTC;
const injected = await ev(`(() => { const s = document.createElement("style"); s.id = "r249-pre";
  s.textContent = ".justify-start{white-space:pre-wrap}"; document.head.appendChild(s);
  return !!document.getElementById("r249-pre"); })()`);
await sleep(900);
const rPre = await ev(PROBE);
const bPre = B(rPre);
note(`  注入 pre-wrap 之后（交付正文）：dbl(innerText)=${bPre.dblIT}（textContent=${bPre.dblTC}）`);
const v2 = collapsedNow && !!injected && bPre.dblIT === bPre.dblTC;
check("V2 尺子有牙：默认折叠（dblIT<dblTC）且注入 pre-wrap 后涨回相等（证明 innerText 量的是渲染面）",
  v2, `默认 dblIT=${b1280.dblIT}/dblTC=${b1280.dblTC}｜注入后 dblIT=${bPre.dblIT}`);
if (!v2) {
  console.log("判读：V2 不过 ⇒ RC=2（这把尺看不见折叠这回事，任何「看得见/看不见」都不许写）");
  edge.kill(); process.exit(2);
}
await shoot("residue_390_prewrap", 390, 900);

writeFileSync(path.join(ROOT, "输出/_scratch/r249_residue_visible.json"),
  JSON.stringify({ base, TEXT, r1280, r390, rPre, v1ok, v2 }, null, 2), "utf-8");
note("V6 原始读数已落 输出/_scratch/r249_residue_visible.json");

edge.kill();
const hard = fails.filter(x => !x.startsWith("图落盘"));
if (hard.length) {
  console.log(`判读：${hard.length} 条判据不成立 ⇒ 读数作废（RC=2）：${hard.join("；")}`);
  process.exit(2);
}
if (b1280.dblIT > 0 || b390.dblIT > 0) {
  console.log(`判读：V3 成立——默认 CSS 下交付正文 innerText 里仍有连续空白（1280=${b1280.dblIT} 390=${b390.dblIT}）` +
    " ⇒ B 型残迹**读者看得见**，产品红，读数照写 ⇒ VIS_RC=3");
  process.exit(3);
}
console.log("判读：V3 成立——默认 CSS 把 B 型并成一格（交付正文 dblIT==0） ⇒ B 型**读者看不见**，A 型仍可见 ⇒ VIS_RC=0");
