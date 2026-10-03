// 轮 259 呈现面：把**被跟踪库里那两个真有同文 `state_change` 的项目**渲到记忆面板上——
// 轮 258 那句"必然同形"是推断，这一轮要么把它拍成照片，要么公开撤回它。
//
// 夹具服务：`输出/scripts/ui_state_pair_server_r259.py`（副本库＋**只一处桩**：`prepare_context` 的 pid，
// 首轮 None→TARGET；LLM 走产品自带 `LLM_MOCK`；只桩检索）。handoff＝`输出/_scratch/r259_handoff.json`，
// 里面有 TARGET/CONTROL 与**那两行的库内 id**（`target_state_change_ids`，现读自轮 257 的 json，不手抄）。
//
// 预登记判据（跑之前写死，跑完不改口；红了只能改**测量**并把理由写在这里，判据实质不许放宽）
//   W0 纯字符串自检跑在 spawn(EDGE) **之前**（轮 246 实测：之后 exit(2) 会撞 Windows libuv 断言变 127）。
//   W1 handoff 读到手（target/那两枚行 id 都在），且面板真挂载（笔记输入框按 placeholder **恰好 1 个**）。
//   W2 🔴 **落点自证**：面板里出现的行 id 集合（从 `data-testid="mem-source-<id>"` 取）**必须包含** handoff 里
//      那两枚 `state_change` 行 id。不含 ⇒ 我拍的不是那两个项目（或被 `LIMIT 40` 挤出去了），RC=2。
//      这条就是 §0.9 那句"能在被测那一侧指到哪个字节"在本仪器里的落点。
//   W3 主读数：那两枚 id 所在行的**整行 innerText 是否逐字相同**——🔴 整行含**出处栏**（轮 258 的复算只比了
//      tag/text/分钟串/blocked/deletable，**没比 source**，这一维本轮第一次量）。两行的 y/宽/行高逐条打印。
//   W4 同屏正对照（尺子不是一律判同）：把面板**所有行**按整行 innerText 归组，要求
//      「总组数 == 总行数 −（目标那对是否相同 ? 1 : 0）」，也就是除目标那一对外**其余行两两不同**。
//      不满足 ⇒ RC=2（这把尺没分辨力，"相同/不同"两个方向都不许写）。
//      🔴 预登记里"另选一个无同文组的项目报 0 组"这一腿改成**同屏正对照**，理由：UI 没有换项目入口
//      （`setProjectId` 唯一写点 `Companion.tsx:377`），换项目要第二处桩或第二次跑；而"会不会一律判同"
//      这一维在同一个面板里就能证——判据实质没放宽。
//   W5 标题句「系统记得的 N 条」== DOM 行数。
//   W6 两档各一张图（1280×1400／390×900），390 档先点「论文·知识库」（那颗是 `lg:hidden`），
//      断言面板盒 `offsetWidth>0`；图字节>0，文件名跑前必须不存在（不覆盖旧图）。
//   W7 横向溢出两档各判一次（红了写进读数，属呈现事实，不作废）。
//   W8 原始读数落 `输出/_scratch/r259_state_pair.json`。
// 🔴 判线（跑前写死）：W3 成立 ⇒ 撤掉轮 258 写下的那条收窄，"两行除顺序外不可区分"从**推断**升级为**目视证据**；
//    W3 不成立 ⇒ **公开撤回**轮 258 那句"必然同形"的推断，并写清是哪一栏（多半是出处栏）把两行区分开的。
//    两种结果都不许自己动 `MemoryPanel.tsx`/`router.py`。
// 退出码：3 = W3 成立（目视坐实，读数照写）／0 = W3 不成立（屏上可区分，该撤回推断）
//        ／2 = 夹具没接上、W2 落点不对、W4 尺子没分辨力（读数作废）
// 用法：PYTHONUTF8=1 起 ui_state_pair_server_r259.py 8197，再
//   node 输出/scripts/ui_verify_r259_state_pair.mjs --base http://127.0.0.1:8197 --port 9667 \
//        --outdir code/yanban/docs/screenshots --prefix r259
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8197";
const cdpPort = argv.port || "9667";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r259";
const ROOT = "E:/AIC智能体迁移包";
const HANDOFF = path.join(ROOT, `输出/_scratch/${prefix}_handoff.json`);
const CHAT_TEXT = "这个方向我还想再看一下，帮我补充几篇";
const NOTE_PH = "例如：我导师只认中文核心期刊";
const CHAT_PH = "说说你想研究什么…";

// ---- W0：不碰浏览器的检查先跑完（放在 spawn 之前）----
{
  const bad = [];
  if (!/[一-龥]/.test(CHAT_TEXT)) bad.push("夹具文本不含中文");
  if (!existsSync(HANDOFF)) bad.push(`handoff 不在盘上：${HANDOFF}（夹具服务没起或没写）`);
  for (const f of [`${prefix}_statepair_1280.png`, `${prefix}_statepair_390.png`])
    if (existsSync(path.join(outdir, f))) bad.push(`图名已存在，会覆盖旧图：${f}`);
  if (bad.length) { console.log(`判读：W0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log("✓ W0 纯字符串自检 + handoff 在场 + 不覆盖旧图（在 spawn 之前）");
}
const H = JSON.parse(readFileSync(HANDOFF, "utf-8"));
const IDS = (H.target_state_change_ids || []).map(Number);
if (IDS.length < 2 || !H.target) {
  console.log(`判读：W0 不过 ⇒ RC=2｜handoff 里那两枚行 id 不齐：${JSON.stringify(H.target_state_change_ids)}`);
  process.exit(2);
}
console.log(`  handoff：TARGET=${H.target}（${H.target_name}）那两行 id=${JSON.stringify(IDS)}｜桩=${H.stub}`);

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r259sp-"));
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
const dump = obj => writeFileSync(path.join(ROOT, `输出/_scratch/${prefix}_state_pair.json`),
  JSON.stringify(obj, null, 2), "utf-8");
const die = async msg => {
  console.log(`判读：${msg} ⇒ RC=2（读数作废）`);
  dump({ aborted: msg, fails, handoff: H });
  edge.kill(); process.exit(2);
};

async function shoot(name, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(1100);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${prefix}_${name}.png`);
  if (existsSync(file)) await die(`图名已存在，拒绝覆盖：${file}`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  check(`V6 图落盘且字节 > 0：${name}`, bytes > 0, `${file}（${bytes} B）`);
  return file;
}

// 行 = 含 [data-testid^="mem-source-"] 的那个祖先 div（源码 :167 那处）；整行 innerText = 人眼在这一格里看到的全部文字
const ROWS = `(() => {
  const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
  const uniq = []; const seen = new Set();
  for (const n of src) { const r = n.closest("div.rounded-lg") || n.parentElement; if (r && !seen.has(r)) { seen.add(r); uniq.push(r); } }
  const title = Array.from(document.querySelectorAll("span")).find(s => /^系统记得的 \\d+ 条$/.test((s.innerText || "").trim()));
  const inputs = Array.from(document.querySelectorAll("input"));
  const box = uniq.length ? uniq[0].closest("div.overflow-y-auto") : null;
  return {
    rowCount: uniq.length,
    titleN: title ? parseInt((title.innerText || "").replace(/\\D/g, ""), 10) : null,
    noteInputs: inputs.filter(i => i.placeholder === ${JSON.stringify(NOTE_PH)}).length,
    chatInputs: inputs.filter(i => i.placeholder === ${JSON.stringify(CHAT_PH)}).length,
    boxW: box ? Math.round(box.getBoundingClientRect().width) : null,
    overflowX: document.documentElement.scrollWidth - window.innerWidth, innerW: window.innerWidth,
    rows: uniq.map((r, i) => {
      const t = (r.innerText || "").replace(/\\r/g, "").trim();
      const b = r.getBoundingClientRect();
      const s = r.querySelector('[data-testid^="mem-source-"]');
      const tid = s ? s.getAttribute("data-testid") : "";
      return { i, text: t, len: t.length, testid: tid,
               dbid: /^mem-source-(\\d+)$/.test(tid) ? parseInt(tid.replace("mem-source-", ""), 10) : null,
               x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) };
    }) };
})()`;

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`document.querySelectorAll('input[placeholder=${JSON.stringify(CHAT_PH)}]').length === 1`);
  if (mounted) break;
}
if (!mounted) await die("聊天页没挂载（夹具服务没起或 dist 没渲出来）");

// ---- 走一轮真对话：pid 由夹具那一处桩落到 TARGET（面板才有 projectId）----
const typed = await ev(`(() => {
  const btn = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (!btn) return { err: "没有发送按钮" };
  const wasDisabled = btn.disabled;
  const box = document.querySelector('input[placeholder=${JSON.stringify(CHAT_PH)}]');
  if (!box) return { err: "找不到聊天输入框" };
  box.focus();
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(box, ${JSON.stringify(CHAT_TEXT)});
  box.dispatchEvent(new Event("input", { bubbles: true }));
  return { value: box.value, wasDisabled, nowDisabled: btn.disabled }; })()`);
await sleep(300);
const wired = !!typed && !typed.err && typed.value === CHAT_TEXT &&
  typed.wasDisabled === true && typed.nowDisabled === false;
check("R0 聊天框接线（值写进去了、发送按钮由 disabled 翻成可用）", wired, JSON.stringify(typed));
if (!wired) await die("R0 不过：交互通道没接上（没有 projectId，面板永远不会出现）");
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return !!b; })()`);
let done = false;
for (let i = 0; i < 45; i++) {
  await sleep(1000);
  done = await ev(`!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (done) break;
}
if (!done) await die("对话那一轮 45 秒没结束（夹具的 LLM_MOCK/检索桩没接上）");
const tabbed = await ev(`(() => {
  const b = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").trim().startsWith("记忆"));
  if (!b) return { err: "没有记忆 tab" }; b.click(); return { text: b.textContent.trim() }; })()`);
note(`  点 tab：${JSON.stringify(tabbed)}`);
let read = null;
for (let i = 0; i < 12; i++) {
  await sleep(900);
  read = await ev(ROWS);
  if (read && read.noteInputs === 1) break;
}
check("W1 面板真挂载（笔记输入框恰好 1 个、聊天输入框恰好 1 个）",
  !!read && read.noteInputs === 1 && read.chatInputs === 1,
  read ? `noteInputs=${read.noteInputs} chatInputs=${read.chatInputs} rowCount=${read.rowCount}` : "没读到");
if (!read || read.noteInputs !== 1) {
  const diag = await ev(`JSON.stringify({ph: Array.from(document.querySelectorAll("input")).map(i => i.placeholder),
    body: (document.body.innerText || "").slice(0, 500)})`);
  note(`  诊断（W1 失败时）：${diag}`);
  await die("W1 不过：面板没挂载 ⇒ 那处桩没让首轮落到 TARGET");
}

const onScreen = read.rows.map(r => r.dbid).filter(x => typeof x === "number");
const hitIds = IDS.filter(x => onScreen.includes(x));
check("W2 落点自证：面板里真看得到那两枚库内行 id（＝拍的就是 TARGET 项目，不是别的）",
  hitIds.length === IDS.length, `要 ${JSON.stringify(IDS)}｜屏上行 id ${JSON.stringify(onScreen)}`);
if (hitIds.length !== IDS.length) {
  note("  诊断：这两行没在这份清单里——可能是被 `LIMIT 40` 挤出去了（面板只取最近 40 条），那就是" +
       "一条呈现事实而不是仪器坏；但本轮读数只能记 RC=2。");
  await die("W2 不过：落点不对");
}

// ---- 1280 档：主读数 + 出图 ----
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1400, deviceScaleFactor: 1, mobile: false });
await sleep(1200);
const r1280 = await ev(ROWS);
const shot1 = await shoot("statepair_1280", 1280, 1400);
check("W7 1280 档无横向溢出", r1280.overflowX <= 1, `scrollWidth-innerWidth=${r1280.overflowX} innerW=${r1280.innerW}`);
check("W5 标题句的 N == DOM 行数", r1280.titleN === r1280.rowCount, `titleN=${r1280.titleN} rowCount=${r1280.rowCount}`);

const byId = new Map(r1280.rows.map(r => [r.dbid, r]));
const pair = IDS.map(x => byId.get(x));
note(`  那两行（库内 id ${JSON.stringify(IDS)}）：y=${JSON.stringify(pair.map(r => r && r.y))} ` +
     `宽=${JSON.stringify(pair.map(r => r && r.w))} 行高=${JSON.stringify(pair.map(r => r && r.h))}`);
for (const r of pair) note(`    id ${r.dbid} 整行文字（${r.len} 字）：${JSON.stringify(r.text)}`);
const w3 = !!pair[0] && !!pair[1] && pair[0].text === pair[1].text && pair[0].len >= 12;
note(`  W3 读数：两行整行文字${w3 ? "**逐字相同**" : "**不同**"}｜差异位置 ` +
     (w3 ? "（无差异）" : JSON.stringify((() => {
       const a = pair[0].text, b = pair[1].text; let i = 0;
       while (i < Math.min(a.length, b.length) && a[i] === b[i]) i++;
       return { firstDiffAt: i, a: a.slice(i, i + 40), b: b.slice(i, i + 40) };
     })())));

const groups = new Map();
for (const r of r1280.rows) { if (!groups.has(r.text)) groups.set(r.text, []); groups.get(r.text).push(r.dbid); }
const dupGroups = Array.from(groups.values()).filter(g => g.length > 1);
const expectGroups = r1280.rowCount - (w3 ? 1 : 0);
const w4 = groups.size === expectGroups && dupGroups.length === (w3 ? 1 : 0) &&
  (!w3 || (dupGroups[0].length === 2 && IDS.every(x => dupGroups[0].includes(x))));
check("W4 同屏正对照：除目标那一对外其余行两两不同（这把尺不是一律判同）", w4,
  `总行数 ${r1280.rowCount}｜归组后 ${groups.size} 组｜重复组 ${JSON.stringify(dupGroups)}`);
if (!w4) await die("W4 不过：正对照与读数同形 ⇒ " + '"' + "相同/不同" + '"' + "两个方向都不许写");

// ---- 390 档 ----
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 900, deviceScaleFactor: 1, mobile: false });
await sleep(1200);
const toggled = await ev(`(() => {
  const b = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").trim().startsWith("论文·知识库"));
  if (!b) return { err: "没有右栏开关按钮" };
  const vis = b.getBoundingClientRect().width > 0;
  if (vis) b.click();
  return { vis, text: b.textContent.trim() }; })()`);
note(`  390 档开右栏：${JSON.stringify(toggled)}`);
let narrow = null;
for (let i = 0; i < 10; i++) {
  await sleep(900);
  narrow = await ev(ROWS);
  if (narrow && narrow.boxW > 0 && narrow.rowCount > 0) break;
}
check("W6b 390 档面板盒子真可见", !!narrow && narrow.boxW > 0 && narrow.rowCount > 0,
  JSON.stringify({ boxW: narrow && narrow.boxW, rowCount: narrow && narrow.rowCount }));
const shot2 = await shoot("statepair_390", 390, 900);
const nById = new Map((narrow ? narrow : { rows: [] }).rows.map(r => [r.dbid, r]));
const nPair = IDS.map(x => nById.get(x));
const w3n = !!nPair[0] && !!nPair[1] && nPair[0].text === nPair[1].text;
check("W3b 窄屏同样读数（两行整行文字是否仍逐字相同）", w3n === w3,
  `窄屏${w3n ? "相同" : "不同"}｜宽屏${w3 ? "相同" : "不同"}`);
check("W7 390 档无横向溢出", narrow.overflowX <= 1,
  `scrollWidth-innerWidth=${narrow.overflowX} innerW=${narrow.innerW} 面板盒 ${narrow.boxW}`);

dump({ handoff: H, w3, w3n, w4, r1280, narrow, toggled, shots: [shot1, shot2] });
note("W8 原始读数已落 输出/_scratch/" + prefix + "_state_pair.json");

edge.kill();
const hard = fails.filter(x => !x.startsWith("V6 图落盘") && !x.startsWith("W7") && !x.startsWith("W3 读数"));
if (hard.length) {
  console.log(`判读：${hard.length} 条自证不成立 ⇒ 读数作废（RC=2）：${hard.join("；")}`);
  process.exit(2);
}
if (w3) console.log(`判读：W3 成立 ⇒ RC=3（被跟踪库里那两行 state_change 在面板上整行文字逐字相同，` +
  `收窄升级为目视证据。图：${shot1}、${shot2}）`);
else console.log(`判读：W3 不成立 ⇒ RC=0（屏上可区分，轮 258 那句"必然同形"的推断要公开撤回。图：${shot1}、${shot2}）`);
process.exit(w3 ? 3 : 0);
