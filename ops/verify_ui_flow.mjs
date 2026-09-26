// UI 取证：2.0 对话页「每轮一个助手气泡」与 [n] 角标能否打开论文详情。
// 前置：msedge --headless=new --remote-debugging-port=9345 --user-data-dir=... <任意 url>
// 用法：node 输出/scripts/verify_ui_flow.mjs [port] [demoBase]
// 退出码：0 全过；1 有断言不通过；2 没能驱动到一轮完整回复（"没测到"绝不报成"通过"）。
const port = process.argv[2] || "9345";
const base = process.argv[3] || "http://47.114.38.125:8041";
const url = `${base}/?page=companion`;
const SAY = "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI；我只有轻薄本没有 GPU，数据可以自己爬。";
const sayJs = JSON.stringify(SAY);

const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const page = list.find(t => t.type === "page");
if (!page) { console.error("没有可连接的页面"); process.exit(2); }
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0; const pending = new Map();
const send = (method, params = {}) => new Promise((res, rej) => {
  const mid = ++id; pending.set(mid, { res, rej }); ws.send(JSON.stringify({ id: mid, method, params }));
});
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) {
    const { res, rej } = pending.get(m.id); pending.delete(m.id);
    m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result);
  }
};
await new Promise(r => ws.onopen = r);
const ev = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true });
  if (r.exceptionDetails) throw new Error((r.exceptionDetails.text || "") + " | " + JSON.stringify(r.exceptionDetails).slice(0, 160));
  return r.result.value;
};
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

await send("Page.navigate", { url });
await sleep(6000);
const typed = await ev(`(() => {
  const ta = document.querySelector("textarea") || document.querySelector("input");
  if (!ta) return "no-input";
  const proto = ta.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, "value").set.call(ta, ${sayJs});
  ta.dispatchEvent(new Event("input", { bubbles: true }));
  return ta.value.length;
})()`);
await sleep(400);
const clicked = await ev(`(() => {
  const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (!b) return "no-button";
  b.click(); return "发送";
})()`);
console.log(`URL ${url}\n输入框=${typed}｜按钮=${clicked}`);
if (typed === "no-input" || clicked === "no-button") { console.log("✗ 没驱动起来"); process.exit(2); }

const SNAP = `(() => {
  const SAY = ${sayJs};
  const all = Array.from(document.querySelectorAll("div")).filter(d =>
    d.className && String(d.className).includes("whitespace-pre-wrap") && d.innerText && d.innerText.length > 40);
  const mine = all.filter(d => d.innerText.trim() !== SAY.trim());
  const anchors = Array.from(document.querySelectorAll("sup,a,button,span"))
    .filter(e => /^\[\d{1,2}\]$/.test(e.textContent.trim())).map(e => e.textContent.trim());
  return JSON.stringify({ total: all.length, mine: mine.length,
    reply: mine.length ? mine[mine.length - 1].innerText : "",
    anchors, cards: document.querySelectorAll("[class*=paper],[class*=Paper]").length });
})()`;
let snap = null, prev = -1, stable = 0;
for (let i = 0; i < 90; i++) {
  await sleep(2000);
  snap = JSON.parse(await ev(SNAP));
  if (snap.reply.length === prev && snap.reply.length > 250) { if (++stable >= 2) break; } else { stable = 0; prev = snap.reply.length; }
}
console.log(`候选气泡 ${snap.total}｜助手气泡 ${snap.mine}｜回复 ${snap.reply.length} 字｜角标 ${snap.anchors.join(",") || "无"}`);
console.log("尾部：" + snap.reply.slice(-130).replace(/\s+/g, " "));
let fail = 0;
if (snap.mine < 1) { console.log("✗ 没有助手气泡"); fail++; }
if (snap.mine > 3) { console.log(`✗ 一轮回复渲染成 ${snap.mine} 个助手气泡`); fail++; }
if (snap.reply.length < 250) { console.log("✗ 回复不足 250 字"); fail++; }
if (!snap.anchors.length) { console.log("△ 本轮无 [n] 角标 → 跳转项未取证（不算通过）"); process.exit(fail ? 1 : 2); }
const before = snap.cards;
await ev(`(() => { const a = Array.from(document.querySelectorAll("sup,a,button,span")).find(e => /^\[\d{1,2}\]$/.test(e.textContent.trim())); a.click(); return a.textContent; })()`);
await sleep(3000);
const after = JSON.parse(await ev(`(() => JSON.stringify({
  cards: document.querySelectorAll("[class*=paper],[class*=Paper]").length,
  drawer: !!document.querySelector("[class*=fixed][class*=z-],[role=dialog]") }))()`));
console.log(`点角标后：论文卡 ${before} → ${after.cards}｜浮层=${after.drawer}`);
if (after.cards <= before && !after.drawer) { console.log("✗ 点角标没打开论文详情"); fail++; }
console.log(fail ? `UI 取证：${fail} 项不通过` : "UI 取证：助手气泡数量、回复完整度、角标跳转全部通过");
process.exit(fail ? 1 : 0);
