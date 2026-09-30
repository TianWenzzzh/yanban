// 轮 185 B5 取证：抽屉里那片 PDF 在**无头 Edge** 下是白的——这是"我改坏了"还是"无头浏览器根本不渲染 iframe PDF"？
// 判法：同一条通道跑两次，一次走改前就有的「阅读 PDF」（不带 #page），一次走新增的「看这页」（带 #page=3）。
// 两次都白 ⇒ 白屏与 B5 无关（无头浏览器缺 PDF 插件），报告里只能写"页码已传给视图"，不能写"阅读器已出图"。
// 若只有带 #page 那次白、不带那次有内容 ⇒ 是我把 src 拼坏了，必须修。
//
// 驱动照抄 ui_verify_r185_pdf.mjs 里已经跑通的那一份（composer 是 input 不是 textarea，发送靠 Enter keydown）——
// 首跑我自己写了一套"点『发送』按钮"，那个按钮不存在，探针直接抛异常，什么都没量到。
import { existsSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8169";
const cdpPort = argv.port || "9451";
const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }
const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r185pdfctl-"));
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
const ws = new WebSocket(list.find(t => t.type === "page").webSocketDebuggerUrl);
let id = 0; const pending = new Map();
ws.addEventListener("message", e => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
});
await new Promise(r => ws.addEventListener("open", r));
// 🔴 send 必须 resolve m.result 而不是整条消息：Runtime.evaluate 的值在 m.result.result.value、
//    exceptionDetails 在 m.result 里。首跑我 resolve 了整条消息，于是每一次 ev() 都静默返回 undefined，
//    探针把"页面没挂载"报成了产品问题——仪器自己读不到数与"被测物不存在"是两件事。
const send = (method, params = {}) => new Promise(res => {
  const i = ++id;
  pending.set(i, m => res(m.result ?? m));
  ws.send(JSON.stringify({ id: i, method, params }));
});
const ev = async expr => {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r?.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 300));
  return r?.result?.value;
};
await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1500, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });

const COMPOSER = `input[placeholder^="说说你想研究"]`;
const CITE = `[data-testid^="cite-"]`;
let mounted = false;
for (let i = 0; i < 30; i++) { await sleep(800); if (await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`)) { mounted = true; break; } }
if (!mounted) {
  // 判红之前先把屏幕上到底有什么打出来——首跑这里只报"没挂载"就退出，什么线索都没留。
  console.log("屏上标题 =", JSON.stringify(await ev(`document.title`)),
    "｜正文前 120 字 =", JSON.stringify(await ev(`(document.body.innerText||"").slice(0,120)`)),
    "｜input 数 =", await ev(`document.querySelectorAll("input").length`),
    "｜placeholder 清单 =", JSON.stringify(await ev(`Array.from(document.querySelectorAll("input")).map(i=>i.placeholder)`)));
  console.log("判读：应用没挂载 ⇒ RC=2"); ws.close(); edge.kill(); process.exit(2);
}

await ev(`(() => { const i = document.querySelector('${COMPOSER}');
  const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
  d.set.call(i, "我们实验室在做光伏功率预测，我想找一个还没人做的点");
  i.dispatchEvent(new Event("input", { bubbles: true }));
  i.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); return 1; })()`);

const clickBtn = t => ev(`(() => { const b = [...document.querySelectorAll("button")].find(x => (x.textContent||"").trim() === ${JSON.stringify(t)});
  if (!b) return "nobutton"; b.click(); return "ok"; })()`);
// iframe 的真实几何 + 它请求的 URL + 里面到底有没有渲染出东西（PDF 插件会在内部放 embed/canvas，或有自身尺寸）
const readFrame = () => ev(`(() => { const f = document.querySelector('[data-testid="pdf-frame"]') || document.querySelector("iframe");
  if (!f) return { present: false };
  const r = f.getBoundingClientRect();
  let inner = "n/a";
  try { inner = f.contentDocument ? f.contentDocument.body.childElementCount : "cross-origin"; } catch (e) { inner = "blocked"; }
  return { present: true, src: f.getAttribute("src"), w: Math.round(r.width), h: Math.round(r.height), inner }; })()`);

for (let i = 0; i < 25; i++) { await sleep(800); if (await ev(`document.querySelectorAll('a[href^="#paper-"]').length`)) break; }
console.log("角标在场：", await ev(`document.querySelectorAll('a[href^="#paper-"]').length`));

console.log("点「阅读 PDF」（改前就有的通道，不带 #page）：", await clickBtn("阅读 PDF"));
await sleep(3000);
const noPage = await readFrame();
console.log("  无页码态 iframe =", JSON.stringify(noPage));

console.log("点正文角标：", await ev(`(() => { const a = document.querySelector('a[href^="#paper-"]'); if (!a) return "nocite"; a.click(); return "ok"; })()`));
for (let i = 0; i < 12; i++) { await sleep(700); if (await ev(`!![...document.querySelectorAll("button")].find(x => (x.textContent||"").trim() === "看这页")`)) break; }
console.log("点「看这页」（B5 新增，带 #page）：", await clickBtn("看这页"));
await sleep(3000);
const withPage = await readFrame();
console.log("  带页码态 iframe =", JSON.stringify(withPage));

const useSrc = withPage.src || noPage.src || "";
const res = await ev(`(async () => { const r = await fetch(${JSON.stringify(base)} + ${JSON.stringify(useSrc)});
  const b = new Uint8Array(await r.arrayBuffer());
  return { http: r.status, type: r.headers.get("content-type"), bytes: b.length, head: String.fromCharCode(...b.slice(0, 5)) }; })()`);
console.log("PDF 资源体检 =", JSON.stringify(res), "｜请求的 URL =", useSrc);

const bothSized = noPage.present && noPage.w > 50 && noPage.h > 50 && withPage.present && withPage.w > 50 && withPage.h > 50;
const srcDiffers = String(noPage.src) !== String(withPage.src) && /#page=3$/.test(String(withPage.src));
const realPdf = res?.head === "%PDF-" && res?.http === 200;
console.log(`判据：两态 iframe 都有非零尺寸=${bothSized}｜src 只差 #page=3=${srcDiffers}｜资源是真 PDF=${realPdf}｜两态内部子元素数=${noPage.inner}/${withPage.inner}`);
console.log("判读：", bothSized && srcDiffers && realPdf
  ? "iframe 尺寸正常、URL 正确、资源是真 PDF ⇒ 无头浏览器不渲染 iframe 内 PDF 属仪器天花板，不是 B5 缺陷；报告只能写「页码已传给视图」，不能写「阅读器已出图」"
  : "两态有差异或尺寸不对 ⇒ 按上面读数继续查（可能是我把 src 拼坏了）");
ws.close(); edge.kill();
