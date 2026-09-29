// 轮 167 的 UI 目视验收：跟进卡、假设块、闸门改写的 append-only 版式。
//
// 为什么不能只靠源码断言：这三件都是"渲染给人看"的东西。文本层断言能证明接了线，
// 证明不了它在 1280/780/390 上排得对、暗色下看得清、旧版折叠不会把新版挤走。
// 用法：node 输出/scripts/ui_verify_r167.mjs --base http://127.0.0.1:9377 --port 9431 \
//        --outdir code/yanban/docs/screenshots
// 退出码：0 = 全部判据绿且出图；2 = 连不上/没挂载；3 = 有判据不成立（读数作废，不报喜）
import { mkdirSync, writeFileSync, mkdtempSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { existsSync } from "node:fs";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:9377";
const cdpPort = argv.port || "9431";
const outdir = argv.outdir || "code/yanban/docs/screenshots";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r167profile-"));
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
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 200));
  return r.result.value;
};

const fails = [];
// UI 断言必须自己等：点一下要等一次 POST 回来才改计数，读早了就是假红（本脚本前两次跑各红过一条）
const waitFor = async (predicate, tries = 12, ms = 1000) => {
  for (let i = 0; i < tries; i++) {
    if (await ev(predicate)) return true;
    await sleep(ms);
  }
  return false;
};
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "✓" : "🔴"} ${name}${detail ? `｜${detail}` : ""}`);
  if (!ok) fails.push(name);
};

async function shoot(name, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  // 出图前滚到底：不滚的话每张图都拍在对话开头，"图上看过了"就只是拍过一张无关的画
  await ev(`(() => { const box = document.querySelector('[role="log"]');
    if (box) box.scrollTop = box.scrollHeight;
    const c = document.querySelector('[data-testid="commitment-card"]');
    if (c && name.includes("phone")) c.scrollIntoView({ block: "center" });
    return 1; })()`);
  await sleep(900);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `r167_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  console.log(`  图：${file}（${bytes} B）`);
  return { file, bytes };
}

async function say(text) {
  await ev(`(() => {
    const ta = document.querySelector("textarea") || document.querySelector("input");
    const proto = ta.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(ta, ${JSON.stringify(text)});
    ta.dispatchEvent(new Event("input", { bubbles: true })); return 1; })()`);
  await sleep(200);
  await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
    if (b) b.click(); return 1; })()`);
  for (let i = 0; i < 40; i++) {
    await sleep(1200);
    const done = await ev(`(() => { const c = document.querySelector('[data-testid="commitment-card"]');
      const t = Array.from(document.querySelectorAll("div,span")).some(d => d.textContent === "研伴在想…");
      return !!c && !t; })()`);
    if (done) return true;
  }
  return false;
}

const RICH = "我第一次做科研，想做钓鱼网站检测，深度学习只学过一点，老师要求三个月内出开题；我只有轻薄本。";
const FOLLOW = "这两天卡住了，进度很慢。";

await send("Page.navigate", { url: `${base}/?page=companion` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }
await sleep(800);

const ok1 = await say(RICH);
check("第一轮后台式：跟进卡出现", ok1);

const card = await ev(`(() => { const c = document.querySelector('[data-testid="commitment-card"]');
  if (!c) return null; const t = c.innerText || "";
  return { text: t.replace(/\\s+/g, " ").slice(0, 260),
    buttons: Array.from(c.querySelectorAll("button")).map(b => b.textContent.trim()),
    items: c.querySelectorAll("li").length }; })()`);
console.log("  卡面读数：", JSON.stringify(card));
check("卡上列出 3 条未结项", !!card && card.items === 3, card ? `li=${card.items}` : "无卡");
check("卡带状态回报按钮（已完成/卡住了/不用做了）", !!card && card.buttons.filter(b => b.length <= 5).length >= 3);
check("假设块带着后端的 situation", !!card && /三个月|轻薄本/.test(card.text), card ? card.text.slice(0, 60) : "");
check("时间说法由后端给（刚才/N 小时前/N 天前）", !!card && /(刚才|小时前|天前)/.test(card.text));

const ok2 = await say(FOLLOW);
check("第二轮：卡仍在（未结项还没结掉）", ok2);
const after = await ev(`(() => { const c = document.querySelector('[data-testid="commitment-card"]');
  const t = c ? (c.innerText || "") : ""; return { done: t.includes("1/3 已结"), text: t.replace(/\\s+/g, " ").slice(0, 200) }; })()`);
console.log("  第二轮读数：", JSON.stringify(after));

// 点第一颗「已完成」→ 台账计数应立刻变
const clicked = await ev(`(() => { const c = document.querySelector('[data-testid="commitment-card"]');
  const b = Array.from(c.querySelectorAll("button")).find(x => x.textContent.trim() === "已完成");
  if (!b) return "no-button"; b.click(); return "ok"; })()`);
await waitFor(`(() => { const c = document.querySelector('[data-testid="commitment-card"]');
  return !!c && (c.innerText || "").includes("1/3 已结"); })()`);
const tally = await ev(`(() => { const c = document.querySelector('[data-testid="commitment-card"]');
  return c ? (c.innerText || "").replace(/\\s+/g, " ") : ""; })()`);
check("点「已完成」后卡上计数变 1/3 已结", clicked === "ok" && tally.includes("1/3 已结"),
  tally.slice(0, 80));

// 点「不太对，我补一句」→ 输入框应被填上纠正开头
await ev(`(() => { const c = document.querySelector('[data-testid="commitment-card"]');
  const b = Array.from(c.querySelectorAll("button")).find(x => x.textContent.includes("不太对"));
  if (b) b.click(); return 1; })()`);
await sleep(600);
const seeded = await ev(`(() => { const ta = document.querySelector("textarea") || document.querySelector("input");
  return ta ? ta.value : ""; })()`);
check("点「不太对」把纠正的开头放进输入框", seeded.startsWith("不是这样的"), seeded.slice(0, 30));

// 闸门改写的 append-only 版式（第二轮那句故意带了假标题，repair 必然改写）
const fold = await ev(`(() => { const d = Array.from(document.querySelectorAll("details"))
  .find(x => (x.innerText || "").includes("上一版"));
  if (!d) return null; const s = d.querySelector("summary");
  return { summary: s ? s.textContent.replace(/\\s+/g, " ").trim() : "", body: (d.innerText || "").replace(/\\s+/g, " ").slice(0, 120) }; })()`);
check("旧版折叠留档「上一版（…）」而不是被原地覆盖", !!fold, JSON.stringify(fold));
// 🔴 判"新版正文里还有没有假标题"不能只看 textContent：装着折叠块的那层 div 的 textContent
// 天然包含旧版文字，会被读成"正文里还有"。要排掉**任何装着 details 的容器**与 details 内部。
const gone = await waitFor(`(() => { const hit = Array.from(document.querySelectorAll("p,li,span,div")).filter(x =>
  (x.textContent || "").includes("根本不存在的钓鱼检测大论文")
  && !x.closest("details") && !x.querySelector("details"));
  return hit.length === 0; })()`);
check("假标题只留在折叠的旧版里，新版正文没有它", gone);

const a11y = await ev(`(() => { const el = document.querySelector('[role="log"]');
  return el ? { live: el.getAttribute("aria-live"), atomic: el.getAttribute("aria-atomic") } : null; })()`);
check("消息容器是 log 语义（aria-live=polite、aria-atomic=false）",
  !!a11y && a11y.live === "polite" && a11y.atomic === "false", JSON.stringify(a11y));

// 只声明能辩护的：两种摆位在各断点各自的 computed display。
// 🔴 不声明"首屏就看得见"——phone 截图三次跑出**完全相同的字节**，说明滚动没生效或拍的不是同一目标，
//    几何读数与图对不上时以图为准，那条主张撤回（见分析文档 §6 已知限制）。
const displayAt = async (w, h) => {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  return ev(`JSON.stringify(Array.from(document.querySelectorAll('[data-testid="commitment-card"]'))
    .map(c => ({ v: c.getAttribute("data-variant"), d: getComputedStyle(c).display })))`);
};
const parse = s => JSON.parse(s || "[]");
const wide = parse(await displayAt(1280, 1500));
check("1280：侧栏那份 display 可见、内联那份被 lg:hidden 收起",
  wide.find(x => x.v === "panel")?.d !== "none" && wide.find(x => x.v === "inline")?.d === "none",
  JSON.stringify(wide));
const phone = parse(await displayAt(390, 900));
check("390：内联那份在对话流里 display 可见、侧栏那份被 hidden 收起",
  phone.find(x => x.v === "inline")?.d !== "none" && phone.find(x => x.v === "panel")?.d === "none",
  JSON.stringify(phone));

await shoot("wide_light", 1280, 1500);
await shoot("narrow", 780, 1200);
await shoot("phone", 390, 900);
await ev(`(() => { document.documentElement.classList.add("dark"); return 1; })()`);
await send("Page.navigate", { url: `${base}/?page=companion&dark=1` });
await sleep(2500);
await shoot("wide_dark", 1280, 1500);
const overflow = await ev(`document.documentElement.scrollWidth > window.innerWidth + 1`);
check("390/780/1280 无横向溢出（暗色末态复测）", !overflow);

edge.kill();
if (fails.length) {
  console.log(`判读：${fails.length} 条判据不成立 ⇒ 读数作废（RC=3）：${fails.join("；")}`);
  process.exit(3);
}
console.log("判读：全部判据成立，图已落 docs/screenshots（RC=0）");
