// 取证：检索全挂时，那条回复下面是否真的渲染出「没有文献依据」提示，并截图。
// 前置：先跑 输出/scripts/force_outage_ui_server.py（默认 8137），再起
//       msedge --headless=new --remote-debugging-port=<port> --user-data-dir=<tmp> about:blank
// 用法：node 输出/scripts/verify_degraded_chip.mjs <cdpPort> <appBase> <outPng>
// 退出码：0 断言全过；1 断言不过；2 根本没驱动到一轮完整回复（「没测到」绝不报成「通过」）。
const port = process.argv[2] || "9345";
const base = process.argv[3] || "http://127.0.0.1:8137";
const out = process.argv[4] || "C:/Users/Public/degraded_chip.png";
const CHIP = "暂时没有文献依据";
const SAY = "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点；我只有轻薄本没有 GPU，数据可以自己爬，导师要求一年内出一篇 SCI。";

const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const page = list.find(t => t.type === "page");
if (!page) { console.error("没有可连接的页面"); process.exit(2); }
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0; const pending = new Map();
const send = (method, params = {}) => new Promise((res, rej) => {
  const mid = ++id; pending.set(mid, { res, rej });
  ws.send(JSON.stringify({ id: mid, method, params }));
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
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error((r.exceptionDetails.text || "") + " | " + JSON.stringify(r.exceptionDetails).slice(0, 160));
  return r.result.value;
};
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

await send("Page.enable");
await send("Network.enable");
await send("Network.setCacheDisabled", { cacheDisabled: true });   // 上一轮用同一 user-data-dir 缓存了 text/plain 的错响应
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: `${base}/?page=companion` });
await sleep(3500);

// 输入框：这个应用的 input 没有 type 属性，按 type=text 找会什么都找不到（踩过）
const typed = await ev(`(() => {
  const box = [...document.querySelectorAll('input, textarea')].find(el => !el.disabled);
  if (!box) return 'NO_INPUT';
  const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set
    || Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value')?.set;
  set.call(box, ${JSON.stringify(SAY)});
  box.dispatchEvent(new Event('input', { bubbles: true }));
  const btn = [...document.querySelectorAll('button')].find(b => /发送|Send/.test(b.textContent||''));
  if (btn) { btn.click(); return 'CLICKED'; }
  box.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', bubbles: true }));
  return 'ENTER';
})()`);
console.log("发送方式:", typed);
if (typed === "NO_INPUT") { console.error("页面上找不到输入框，无法取证"); process.exit(2); }

let chip = false, bubbles = 0, waited = 0;
while (waited < 180000) {
  await sleep(3000); waited += 3000;
  const st = await ev(`(() => {
    const body = document.body.innerText;
    const mine = ${JSON.stringify(SAY.slice(0, 12))};
    const assistantish = [...document.querySelectorAll('div,p')].filter(el =>
      el.children.length === 0 && el.textContent && !el.textContent.includes(mine)).length;
    return { chip: body.includes(${JSON.stringify(CHIP)}),
             bubbles: assistantish,
             state: (body.match(/状态|CLARIFY|SCREEN|DELIVER/) || [''])[0],
             tail: body.slice(-160) };
  })()`);
  chip = st.chip; bubbles = st.bubbles;
  console.log(`+${waited / 1000}s chip=${chip} 文本块=${bubbles} 状态=${st.state}`);
  if (chip) break;
  if (waited > 45000 && bubbles > 0 && !chip) {
    console.log("已出现助手内容但 chip 未出现，再等一轮就判定");
    if (waited > 90000) break;
  }
}

const shot = await send("Page.captureScreenshot", { format: "png" });
const fs = await import("node:fs");
fs.writeFileSync(out, Buffer.from(shot.data, "base64"));
console.log("截图:", out);

const hard = await ev(`(() => {
  const el = [...document.querySelectorAll('span')].find(s => (s.textContent||'').includes(${JSON.stringify(CHIP)}));
  return el ? { text: el.textContent, title: el.getAttribute('title') || '', cls: el.className } : null;
})()`);
console.log("chip 节点:", JSON.stringify(hard));
let fail = 0;
if (!chip) { console.error("断言不过：页面上没有降级提示"); fail = 1; }
if (!hard || !hard.title) { console.error("断言不过：chip 上没有具体源名的悬停信息"); fail = 1; }
if (bubbles === 0) { console.error("根本没驱动到一轮回复（不算通过）"); fail = 2; }
process.exit(fail);
