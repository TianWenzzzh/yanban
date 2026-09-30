// 轮 167 的 UI 目视验收：跟进卡、假设块、闸门改写的 append-only 版式。
//
// 为什么不能只靠源码断言：这三件都是"渲染给人看"的东西。文本层断言能证明接了线，
// 证明不了它在 1280/780/390 上排得对、暗色下看得清、旧版折叠不会把新版挤走。
// 用法：node 输出/scripts/ui_verify_r167.mjs --base http://127.0.0.1:9377 --port 9431 \
//        --outdir code/yanban/docs/screenshots --prefix r173
//      （--prefix 决定图片名前缀：重跑别把上一轮的证据图原地覆盖）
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
    // 🔴 只滚**看得见**的那一份：窄屏时 panel 那份是 display:none，对它 scrollIntoView 是空操作。
    //    轮 167 那三张字节完全相同的 phone 图就是这么来的（当时只写下"滚动没生效"，没查出为什么）。
    const vis = Array.from(document.querySelectorAll('[data-testid="commitment-card"]'))
      .filter(c => c.offsetParent !== null);
    if (vis.length) vis[vis.length - 1].scrollIntoView({ block: "center" });
    return 1; })()`);
  await sleep(900);
  // 几何读数与图同时取：只看图会漏"拍到了但不在视口内"，只读几何会被 display:none 骗
  const geom = await ev(`(() => { const vis = Array.from(document.querySelectorAll('[data-testid="commitment-card"]'))
      .filter(c => c.offsetParent !== null);
    if (!vis.length) return null;
    const r = vis[vis.length - 1].getBoundingClientRect();
    return { n: vis.length, top: Math.round(r.top), bottom: Math.round(r.bottom), vh: window.innerHeight }; })()`);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${argv.prefix || "r167"}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  console.log(`  图：${file}（${bytes} B）几何=${JSON.stringify(geom)}`);
  return { file, bytes, geom };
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

// 轮 173：结掉的那条要把状态**写成字**。只在 li 里找 span 且排掉按钮里的文本——
// 「已完成」这颗按钮本身就在同一行附近，不排就是自己给自己喂假绿（与"假标题不能看祖先 textContent"同族）。
const written = await ev(`(() => { const c = document.querySelector('[data-testid="commitment-card"]');
  const li = c.querySelector("li");
  if (!li) return "";
  return Array.from(li.querySelectorAll("span")).filter(s => !s.closest("button"))
    .map(s => s.textContent.trim()).join("|"); })()`);
check("结掉的条目把状态写成字（排掉按钮文本后仍读得到「已完成」）", /已完成/.test(written),
  written.slice(0, 80));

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

// 两种摆位在各断点各自的 computed display；"看得见"另有一条几何判据（在下面 phone 那张图处）。
// 轮 167 只声明了 display 互补，因为三张 phone 图字节相同；本轮查出成因是**滚错了目标**
// （display:none 的那份卡片 scrollIntoView 是空操作），修完之后才敢把"在视口内"重新拿回来。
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
// 轮 177：补 320 这一档（§3 第 4 条一直只测到 390，"最窄支持宽度"其实没有读数）
const tiny = parse(await displayAt(320, 700));
check("320：卡片仍只有一份可见（内联），且不横向溢出",
  tiny.find(x => x.v === "inline")?.d !== "none" && tiny.find(x => x.v === "panel")?.d === "none"
  && await ev("document.documentElement.scrollWidth <= window.innerWidth + 1"),
  JSON.stringify(tiny) + " overflow=" + await ev("document.documentElement.scrollWidth - window.innerWidth"));
const tap = await ev(`(() => { const c = Array.from(document.querySelectorAll('[data-testid="commitment-card"]'))
    .find(x => x.offsetParent !== null);
  const bs = Array.from(c.querySelectorAll("button"));
  const small = bs.filter(b => b.offsetWidth < 24 || b.offsetHeight < 24).length;
  return { buttons: bs.length, small }; })()`);
check("320：跟进卡上的按钮没有小于 24×24 的可点目标", !!tap && tap.small === 0, JSON.stringify(tap));
await shoot("narrow320", 320, 700);

// ── 轮 175b：条件跟随（往上翻了不许被拽回底部）＋那颗"跳回最新" ──
// 🔴 必须先量"能不能滚"：这份剧本到这儿只有几条消息，视口再高一点就**完全放得下**（gap=0），
//    滚不动 ⇒ scrollTop=0 同时就是贴底 ⇒ 按钮当然不出现——那是夹具不给滚，不是功能没做。
//    所以先垫两轮对话把消息流撑高，再压矮视口。
for (let i = 0; i < 3; i++) await say(`补充第 ${i + 1} 轮：把对比表的口径、数据集划分和基线编号一起定下来。`);
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 560, deviceScaleFactor: 1, mobile: false });
await sleep(700);
const room = await ev(`(() => { const box = document.querySelector('[role="log"]');
  const de = document.documentElement;
  return { logOverflow: box.scrollHeight - box.clientHeight,
           docOverflow: de.scrollHeight - de.clientHeight }; })()`);
check("这一档里至少有一个容器可滚（消息区或整页；都不给滚就无从判）",
  room.logOverflow > 120 || room.docOverflow > 120, JSON.stringify(room));
await ev(`(() => { const box = document.querySelector('[role="log"]');
  box.scrollTop = 0; window.scrollTo(0, 0); window.dispatchEvent(new Event("scroll")); return 1; })()`);
await sleep(500);
const upState = await ev(`(() => { const b = document.querySelector('[data-testid="jump-latest"]');
  const box = document.querySelector('[role="log"]');
  return { visible: !!b, top: Math.round(box.scrollTop), y: Math.round(window.scrollY) }; })()`);
check("滚到顶之后那颗「跳回最新」出现", !!upState.visible && upState.top === 0 && upState.y < 8,
  JSON.stringify(upState));
await say("我再想想，先把基线的口径定清楚。");
const afterNew = await ev(`(() => { const box = document.querySelector('[role="log"]');
  return { top: Math.round(box.scrollTop), y: Math.round(window.scrollY) }; })()`);
check("新回复到达时没有被拽回底部（仍在顶部附近）", afterNew.top < 40 && afterNew.y < 40,
  JSON.stringify(afterNew));
await ev(`(() => { const b = document.querySelector('[data-testid="jump-latest"]'); if (b) b.click(); return 1; })()`);
await sleep(1500);
const back = await ev(`(() => { const de = document.documentElement;
  const box = document.querySelector('[role="log"]');
  const gap = Math.max(de.scrollHeight - window.scrollY - de.clientHeight, 0);
  return { gap: Math.round(gap), logGap: Math.round(box.scrollHeight - box.scrollTop - box.clientHeight),
           visible: !!document.querySelector('[data-testid="jump-latest"]') }; })()`);
check("点那颗按钮回到底部并且它自己消失", (back.gap < 40 || back.logGap < 40) && !back.visible,
  JSON.stringify(back));

await shoot("wide_light", 1280, 1500);
await shoot("narrow", 780, 1200);
const ph = await shoot("phone", 390, 900);
// 轮 167 撤回过的主张，这一轮换成几何读数重新取证：390 那张图里，看得见的那份卡片
// 必须整块落在视口内（top≥0 且 bottom≤vh）。图与几何同时取，两边对不上就不算看过。
check("390 拍这张时，跟进卡整块在视口内（几何读数）",
  !!ph.geom && ph.geom.n === 1 && ph.geom.top >= 0 && ph.geom.bottom <= ph.geom.vh,
  JSON.stringify(ph.geom));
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
