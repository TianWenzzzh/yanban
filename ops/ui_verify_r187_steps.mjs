// 轮 187 B7 composer 工具可见可拒（U11）：发送前就看得见「这一步会做什么」，勾掉「本轮不检索」必须
// 真的一个外呼都不发，并且回复带上「本轮无文献依据」——而且这条提示不许长成「检索挂了」的样子。
//
// 用法：node 输出/scripts/ui_verify_r187_steps.mjs --base http://127.0.0.1:8171 --port 9452 \
//         --outdir code/yanban/docs/screenshots --prefix r187
// 退出码：0 = 判据全绿且出图；2 = 连不上/没挂载；3 = 有判据不成立（读数作废，不报喜）
//
// 🔴 判据先写死再跑（闸门纪律）：
// ① 清单只有一个真相：屏上那三行的 label 与 tool 必须逐串等于 GET /companion/chat/steps 返回的值，
//    可勾掉的那颗只许有一颗，且文案取自后端的 decline_label。
// ② 「勾掉 ⇒ 零外呼」不看界面，看**桩服务自己记的账**（/_probe/calls）：同一句话不勾必须 +1，勾了必须 +0。
//    只看"没有结果"会漏掉"查了但被清空"这一种。
// ③ 拒绝 ≠ 故障：勾掉那一轮的回复必须有 note-strip-declined 且**没有** note-strip-failure；
//    正常轮两个都不许有。
// ④ 闸门没被绕过：勾掉那一轮没有论文池，屏上引用角标的净增量必须为 0（有 [1] 还在就是假依据）。
// ⑤ 进度条上被勾掉的那一步必须显示成 skipped（拿不到就明写没抓到，不许当成通过）。
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8171";
const cdpPort = argv.port || "9452";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r187";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r187steps-"));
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
const checks = [];
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "✓" : "🔴"} ${name}${detail ? `｜${detail}` : ""}`);
  checks.push({ name, ok: !!ok, detail });
  if (!ok) fails.push(name);
};

async function shoot(name, w, h, scrollSel) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  if (scrollSel) {
    await ev(`(() => { const el = document.querySelector('${scrollSel}');
      if (el) el.scrollIntoView({ block: "end" }); return 1; })()`);
    await sleep(500);
  }
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${prefix}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
  return file;
}

const COMPOSER = `input[placeholder^="说说你想研究"]`;
const STEPS = `[data-testid="composer-steps"]`;

await send("Page.enable");
await send("Runtime.enable");
await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }

// 网络层哨兵：记 method + URL + 请求体。必须在 Page.navigate 之后装（导航会换掉整个 window），
// 并且要用自己发的一条请求证明它真的在数（否则"没记录"分不清是产品没发还是仪器没接）。
await ev(`(() => { window.__reqs = [];
  const f = window.fetch;
  window.fetch = (...a) => {
    const u = typeof a[0] === "string" ? a[0] : (a[0] && a[0].url) || "";
    const body = (a[1] && typeof a[1].body === "string") ? a[1].body : "";
    window.__reqs.push({ m: (a[1] && a[1].method) || "GET", u: u.replace(location.origin, ""), body });
    return f(...a); };
  return "on"; })()`);
const selfcount = await ev(`(async () => { await fetch("/companion/chat/steps");
  return window.__reqs.length; })()`);
check("仪器自检：fetch 哨兵装在现役 document 上（自己发一条必须数到 1）",
  selfcount === 1, `selfcount=${selfcount}`);
await ev(`window.__reqs = []`);

// 后端那份清单（对账用的权威侧，从 Node 直连，不拿前端读到的 JSON 给自己作证）
const back = await (await fetch(`${base}/companion/chat/steps`)).json();
const declinable = back.declinable || [];
check("后端只把检索这一步标成可拒", JSON.stringify(declinable) === JSON.stringify(["search"]),
  `declinable=${JSON.stringify(declinable)}`);
const declineLabel = (back.steps.find(s => s.id === declinable[0]) || {}).decline_label || "";
check("可拒那颗带后端文案", !!declineLabel, `decline_label=${JSON.stringify(declineLabel)}`);

const readSteps = () => ev(`(() => {
  const box = document.querySelector('${STEPS}');
  const rows = box ? Array.from(box.querySelectorAll('[data-testid^="composer-step-"]')).map(r => ({
    id: r.getAttribute("data-testid").replace("composer-step-", ""),
    text: r.innerText.replace(/\\s+/g, " ").trim(),
    tool: (r.querySelector("code") || {}).innerText || "",
  })) : [];
  const labels = box ? Array.from(box.querySelectorAll('[data-testid^="step-decline-"]')) : [];
  const inputs = box ? Array.from(box.querySelectorAll('[data-testid^="step-decline-"] input')) : [];
  return { rows,
    checks: labels.map(l => ({ id: l.getAttribute("data-testid").replace("step-decline-", ""),
                               label: l.innerText.replace(/\\s+/g, " ").trim() })),
    checkVisible: inputs.length === 1 && (() => { const b = inputs[0].getBoundingClientRect();
      return b.width > 0 && b.height > 0 && b.right <= window.innerWidth && b.left >= 0; })(),
    progress: !!document.querySelector('[data-testid="step-progress"]'),
    anchors: document.querySelectorAll('a[href^="#paper-"]').length,
    declined: !!document.querySelector('[data-testid="note-strip-declined"]'),
    failed: !!document.querySelector('[data-testid="note-strip-failure"]'),
    declinedText: ((document.querySelector('[data-testid="note-strip-declined"]') || {}).innerText || "").trim(),
    strips: Array.from(document.querySelectorAll('[data-testid^="note-strip-"]'))
      .map(e => e.getAttribute("data-testid") + "=" + e.innerText.replace(/\\s+/g, " ").trim()),
    overflowX: document.documentElement.scrollWidth - window.innerWidth }; })()`);

const s0 = await readSteps();
check("发送前输入框上方就有「这一步会做什么」清单，三行齐全",
  s0.rows.length === 3 && s0.rows.map(r => r.id).join(",") === back.steps.map(x => x.id).join(","),
  `ids=${s0.rows.map(r => r.id).join(",")}`);
const mismatch = back.steps.filter(bs => {
  const row = s0.rows.find(r => r.id === bs.id);
  return !row || !row.text.includes(bs.label) || row.tool !== bs.tool;
});
check("每一行的文案与工具名逐串等于后端那份（前端没有第二份真相）",
  mismatch.length === 0, mismatch.map(m => m.id).join(","));
check("屏上可勾掉的那颗只有一颗，且文案来自后端",
  s0.checks.length === 1 && s0.checks[0].label === declineLabel,
  `checks=${JSON.stringify(s0.checks)}`);
check("发送前不显示进度条（进度条是发送之后的事，别混成一块）", s0.progress === false);

const typeAndSend = text => ev(`(() => {
  const el = document.querySelector('${COMPOSER}');
  const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
  set.call(el, ${JSON.stringify(text)});
  el.dispatchEvent(new Event("input", { bubbles: true }));
  el.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
  return el.value; })()`);

const waitIdle = async (maxMs = 30000) => {
  const t0 = Date.now();
  for (;;) {
    const busy = await ev(`!!document.querySelector('[data-testid="step-progress"]')`);
    if (!busy) return true;
    if (Date.now() - t0 > maxMs) return false;
    await sleep(150);
  }
};

// 盯进度条上检索那一行的状态字，把这期间出现过的所有 glyph 都收下来。
// 🔴 首跑只取"第一个快照"就把 ○(pending) 判成错：pending 是那一刻的真实状态，不是缺陷。
// 要看的是这一行**整个过程中出现过什么**，所以采集合，不采首帧。
const watchRow = async (maxMs = 20000) => {
  const seen = new Set();
  const t0 = Date.now();
  for (;;) {
    const m = await ev(`(() => { const p = document.querySelector('[data-testid="step-progress"]');
      if (!p) return ""; const row = Array.from(p.children).find(r => r.innerText.includes("检索文献"));
      return row ? row.innerText.trim().slice(0, 1) : ""; })()`);
    if (m) seen.add(m);
    const alive = await ev(`!!document.querySelector('[data-testid="step-progress"]')`);
    if (!alive || Date.now() - t0 > maxMs) break;
    await sleep(70);
  }
  return Array.from(seen).join("");
};

const calls = async () => (await (await fetch(`${base}/_probe/calls`)).json()).calls;
const SAY = "我们实验室在做光伏功率预测，我想找一个还没人做的点，有两年历史数据，想赶在明年春天投一篇";

// ── 第一轮：不勾（正向对照，证明这句话本来就会触发检索）──────────────────
const c0 = await calls();
const a0 = (await readSteps()).anchors;
await typeAndSend(SAY);
const normalMark = await watchRow();
const done1 = await waitIdle();
const c1 = await calls();
const s1 = await readSteps();
check("第一轮跑完了（进度条收起来了）", done1 && s1.rows.length === 3);
check("正向对照：不勾的时候后端桩真的被调用了一次", c1 - c0 === 1, `calls ${c0} → ${c1}`);
check("正常轮既不该说「你勾掉了」也不该说「查不动」",
  s1.declined === false && s1.failed === false, `strips=${JSON.stringify(s1.strips)}`);
check("不勾那一轮，检索那一步出现过「正在跑/跑完」，全程没装成 skipped",
  /◦|✓/.test(normalMark) && !normalMark.includes("−"), `marks=${normalMark}`);
check("不勾那一轮回复里有真引用角标（闸门在跑，池子也在）",
  s1.anchors - a0 >= 1, `anchors ${a0} → ${s1.anchors}`);
const req1 = (await ev(`window.__reqs.filter(r => r.u.includes("/chat/stream")).slice(-1)[0] || {}`));
check("第一轮请求体把 no_search 说成 false（默认就是允许检索）",
  /"no_search":\s*false/.test(req1.body || ""), `body=${(req1.body || "").slice(0, 120)}`);
await shoot("normal_1280", 1280, 1500, STEPS);

// ── 第二轮：勾掉「本轮不检索」──────────────────────────────────────────────
const ticked = await ev(`(() => { const c = document.querySelector('${STEPS} [data-testid^="step-decline-"] input');
  if (!c) return "missing"; c.click(); return "checked=" + c.checked; })()`);
check(`勾掉那颗复选框（${ticked}）`, String(ticked).endsWith("true"));

const c2 = await calls();
const a1 = (await readSteps()).anchors;
await typeAndSend(SAY + "（这句只想先听你说思路，别查库）");
const declinedMark = await watchRow();
const done2 = await waitIdle();
const c3 = await calls();
const s2 = await readSteps();
check("第二轮跑完了", done2);
check("勾掉之后外呼次数一点没涨（桩服务自己记的账）", c3 - c2 === 0, `calls ${c2} → ${c3}`);
const req2 = (await ev(`window.__reqs.filter(r => r.u.includes("/chat/stream")).slice(-1)[0] || {}`));
check("第二轮请求体把 no_search 说成 true", /"no_search":\s*true/.test(req2.body || ""),
  `body=${(req2.body || "").slice(0, 120)}`);
check("进度条上检索那一步全程只有 skipped（没装成在跑，也没装成跑完）",
  declinedMark === "−", `marks=${declinedMark}`);
check("这条回复带「本轮无文献依据」的提示条", s2.declined === true, s2.declinedText);
check("拒绝没有被显示成故障（note-strip-failure 必须缺席）", s2.failed === false,
  `strips=${JSON.stringify(s2.strips)}`);
check("闸门没被绕过：勾掉那一轮引用角标净增为 0",
  s2.anchors - a1 === 0, `anchors ${a1} → ${s2.anchors}`);
await shoot("declined_1280", 1280, 1500, STEPS);

// ── 窄屏：这一行会不会把输入区挤到横向溢出、那颗勾还点得到吗 ──────────────
await shoot("steps_390", 390, 1200, STEPS);
const narrow = await readSteps();          // 必须在改完视口之后读，读早了测的还是 1280
check("390 档那颗「本轮不检索」的勾仍在可视区内（点得到才算可拒）",
  narrow.checkVisible === true, `checkVisible=${narrow.checkVisible}`);
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1500, deviceScaleFactor: 1, mobile: false });
await sleep(500);
const wideAgain = await readSteps();
check("1280 档横向溢出为 0", wideAgain.overflowX <= 0, `overflowX=${wideAgain.overflowX}`);
check("390 档横向溢出为 0（清单折得下）", narrow.overflowX <= 0, `overflowX=${narrow.overflowX}`);
check("三张图取自三个时刻（B5 那次两张同字节＝同一屏拍两遍）",
  statSync(path.join(outdir, `${prefix}_normal_1280.png`)).size
  !== statSync(path.join(outdir, `${prefix}_declined_1280.png`)).size);

console.log(`\n读数：判据 ${checks.length} 条，红 ${fails.length} 条`);
if (fails.length) console.log(`未过：${fails.join(" / ")}`);
edge.kill();
process.exit(fails.length ? 3 : 0);
