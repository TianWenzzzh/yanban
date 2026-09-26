// 布局探针：用 headless Edge 的 CDP 在指定宽度下量「横向溢出 + 发送按钮可点性」。
// 用法：node 输出/scripts/probe_layout.mjs <devtoolsPort> <url>
// 前置：msedge --headless=new --remote-debugging-port=<port> --window-size=W,H <url>
const port = process.argv[2] || "9333";
const urlMatch = process.argv[3] || "";
const W = Number(process.argv[4] || 390);
const H = Number(process.argv[5] || 844);

const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const page = list.find(t => t.type === "page" && (!urlMatch || t.url.includes(urlMatch)));
if (!page) {
  console.error("没找到目标页面：", list.map(t => `${t.type} ${t.url}`).join("\n"));
  process.exit(1);
}

const ws = new WebSocket(page.webSocketDebuggerUrl);
const expr = `(${function () {
  const de = document.documentElement;
  const send = Array.from(document.querySelectorAll("button")).find(b => b.textContent.trim() === "发送");
  let hit = null, rect = null;
  if (send) {
    const r = send.getBoundingClientRect();
    rect = [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)];
    const top = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
    hit = !!top && (top === send || send.contains(top));
  }
  const offenders = Array.from(document.querySelectorAll("body *"))
    .filter(el => el.getBoundingClientRect().right > de.clientWidth + 1)
    .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right)
    .slice(0, 6)
    .map(el => `${el.tagName}.${String(el.className).slice(0, 46)}→${Math.round(el.getBoundingClientRect().right)}`);
  const rail = document.querySelector("aside");
  return {
    vw: de.clientWidth, scrollW: de.scrollWidth, overflowX: de.scrollWidth > de.clientWidth + 1,
    sidebarW: rail ? Math.round(rail.getBoundingClientRect().width) : null,
    sendRect: rect, sendClickable: hit, offenders,
  };
}})()`;

await new Promise(res => { ws.onopen = res; });
const pending = new Map();
ws.onmessage = ev => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
};
let seq = 0;
const cdp = (method, params = {}) => new Promise(res => {
  const id = ++seq;
  pending.set(id, res);
  ws.send(JSON.stringify({ id, method, params }));
});

await cdp("Page.enable");
await cdp("Emulation.setDeviceMetricsOverride",
  { width: W, height: H, deviceScaleFactor: 2, mobile: true });   // 真·CSS 像素宽度，不受系统 DPI 影响
await new Promise(res => setTimeout(res, 1200));

const out = await cdp("Runtime.evaluate",
  { expression: expr, returnByValue: true, awaitPromise: true });

if (process.argv[6]) {   // 传第 6 个参数就顺手截一张同宽度的图
  const shot = await cdp("Page.captureScreenshot", { format: "png" });
  if (shot.result?.data) {
    const { writeFileSync } = await import("node:fs");
    writeFileSync(process.argv[6], Buffer.from(shot.result.data, "base64"));
    console.error("截图已存 " + process.argv[6]);
  }
}
ws.close();
const val = out.result?.result?.value;
console.log(JSON.stringify({ target: `${W}x${H}`, ...val }, null, 1));
if (!val) { console.error(out.error || "无结果"); process.exit(1); }
process.exit(val.overflowX || val.sendClickable === false ? 1 : 0);
