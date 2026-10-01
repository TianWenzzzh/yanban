#!/usr/bin/env node
// 轮 220 只读量尺探针（零模型调用、不碰线上库）：S3 的「列表行」在浏览器面两次都报 0（r210、r219），
// 而两张截图明明是编号列表。这里用静态夹具复刻屏上形状，把 innerText 的真实形状打出来，
// 分清三种解释：① `<ol>` 的编号是 ::marker 生成内容、不进 innerText；② 注入字符串把换行折掉了；
// ③ 判据拿的节点不是气泡本体。
//
// 判据（跑前写死，跑完不改口）：
//   F1 = markdown 渲染后的有序列表（<ol><li>1. Alpha</li>…，与 r219 截图同形）
//   F2 = 正文里自带编号的纯文本（pre-wrap 里 "1. Alpha\n2. Beta\n3. Gamma"）
//   F3 = 一句话（负控，两把尺都必须 0）
//   预登记：F2 的 文本尺 listLines 必须 =3（这条 Node 侧预检已证）；
//           若 F1 的 文本尺 =0 而 <li> 计数 =3 ⇒ 根因是 ①（编号在 ::marker 里，行首没有数字），
//           若 F1 的 innerText 里根本没有换行 ⇒ 根因是 ②；两者都不成立 ⇒ RC=3 换假设。
// 退出码：0=读数与预登记一致；2=起不来浏览器/夹具没建起来；3=读数与预登记不符（要换假设，不能直接改判据）。
// 用法：node 输出/scripts/probe_r220_list_ruler_static.mjs --port 9491
import { existsSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { spawn } from "node:child_process";

const argv = process.argv.slice(2);
const arg = (k, d) => { const i = argv.indexOf(`--${k}`); return i >= 0 ? argv[i + 1] : d; };
const cdpPort = arg("port", "9491");

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const profile = mkdtempSync(path.join(tmpdir(), "r220ruler-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--no-first-run", "--window-size=1280,900",
  "about:blank"], { stdio: "ignore" });

let version = null;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); break; }
  catch { await sleep(500); }
}
if (!version) { console.log(`判读：连不上 CDP :${cdpPort} ⇒ RC=2`); edge.kill(); process.exit(2); }
const page = (await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json()).find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0; const pending = new Map();
ws.onmessage = e => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) {
    const { res, rej } = pending.get(m.id); pending.delete(m.id);
    m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result);
  }
};
await new Promise(r => ws.onopen = r);
const send = (method, params = {}) => new Promise((res, rej) => {
  const mid = ++id; pending.set(mid, { res, rej });
  ws.send(JSON.stringify({ id: mid, method, params }));
});
const ev = async expr => {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 300));
  return r.result.value;
};
await send("Page.enable");
await send("Page.navigate", { url: "about:blank" });
await sleep(400);

// 与仪器同一份尺子（LIST_SRC / 注入实现里的形状），逐字搬过来，不写第二把
const LIST_SRC = "^\\s*(?:[-*·]|\\d+[.、)])\\s+";
const measure = html => ev(`(() => {
  document.body.innerHTML = ${JSON.stringify(html)};
  const bub = document.querySelector('[data-bub]');
  const raw = bub ? (bub.innerText || "") : "";
  const listCount = raw.split("\\n").filter(l => new RegExp(${JSON.stringify(LIST_SRC)}).test(l)).length;
  return { inner: raw, lines: raw.split("\\n").length, listCount,
           liCount: bub ? bub.querySelectorAll("li").length : -1,
           olCount: bub ? bub.querySelectorAll("ol,ul").length : -1,
           dispLi: bub ? (() => { const li = bub.querySelector("li");
              return li ? getComputedStyle(li).display : "no-li"; })() : "no-bub" };
})()`);

const FIXTURES = [
  ["F1 <ol> 渲染（r219 截图同形）",
    `<div data-bub style="white-space:pre-wrap">好的，以下是三条建议：\n<ol><li>1. Alpha</li><li>2. Beta</li><li>3. Gamma</li></ol></div>`],
  ["F2 纯文本自带编号",
    `<div data-bub style="white-space:pre-wrap">好的，以下是三条建议：\n1. Alpha\n2. Beta\n3. Gamma</div>`],
  ["F3 一句话（负控）",
    `<div data-bub style="white-space:pre-wrap">先确认你的数据集是哪一个。</div>`],
];

let rc = 0;
const rows = [];
try {
  for (const [name, html] of FIXTURES) {
    const r = await measure(html);
    rows.push([name, r]);
    console.log(`〔${name}〕innerText=${JSON.stringify(r.inner).slice(0, 210)}`);
    console.log(`    行数=${r.lines} 文本尺列表行=${r.listCount} <li>=${r.liCount} <ol/ul>=${r.olCount} li display=${r.dispLi}`);
  }
  const [f1, f2, f3] = rows;
  console.log("---");
  // F2 是正对照：文本尺必须数得出 3 行
  if (f2[1].listCount !== 3) {
    console.log(`🔴 F2 文本尺=${f2[1].listCount}（要 3）⇒ 这把文本尺本身坏了，后面的读数不作数`);
    rc = 3;
  } else {
    console.log("✓ F2 正对照：正文自带编号时文本尺数得出 3 行");
  }
  if (f3[1].listCount !== 0 || f3[1].liCount !== 0) {
    console.log(`🔴 F3 负控：文本尺=${f3[1].listCount} <li>=${f3[1].liCount}（都要 0）⇒ 尺子见啥都数`);
    rc = 3;
  } else {
    console.log("✓ F3 负对照：一句话两把尺都是 0");
  }
  if (rc === 0) {
    if (f1[1].listCount === 0 && f1[1].liCount === 3) {
      console.log(`🔴 F1：文本尺=0 而 <li>=3（li display=${f1[1].dispLi}）⇒ 根因＝屏上的编号是 <ol> 生成的标记、`
        + `不进 innerText，行首因此是列表项本体文字；浏览器面的「有没有回清单」只能数 DOM 结构（li/ol），`
        + `文本尺只在「正文自己写编号」那种形状上有效。未决 22 由此定性，修法＝判据加一条 <li> 计数并把这条接进预检。`);
    } else if (f1[1].lines === 1) {
      console.log("🔴 F1：innerText 整段没有换行 ⇒ 根因＝换行被折掉（解释②），要改注入取文本的方式。");
    } else {
      console.log(`🔴 F1 读数与两种解释都不合（文本尺=${f1[1].listCount} <li>=${f1[1].liCount} 行数=${f1[1].lines}）`
        + "⇒ 换假设，本轮不改判据。RC=3");
      rc = 3;
    }
  }
  console.log(`判读：${rc === 0 ? "F1/F2/F3 三格如预登记 ⇒ PROBE_RC=0" : "读数与预登记不符 ⇒ PROBE_RC=3"}`);
} finally {
  edge.kill();
}
process.exit(rc);
