// 轮 195：把 B1「证据底座计数条」那条目视判据重新量一遍并留档。
//
// 为什么要重跑：独立评审指出 `ui_verify_r183_basis.mjs` 当年只在屏幕上看过图，
// 没有任何一份 CDP 读数日志落盘（盘上只有 r183 的图与植入日志），而且那台仪器今天已经开不动
// 这版界面了（它靠「研伴在想…」这个忙等哨兵，现在这句不在了 ⇒ 发完第一轮就去读，读到 null）。
// 本仪器改用轮 193 那套已被证明能驱动当前界面的工装：发完消息**轮询计数条本身**，
// 而不是猜一个忙等文案。
//
// 判据（跑前写死；首跑两次都是仪器自己的错，见下"仪器故障台账"，产品读数一条都没取到）：
//  G1 对话页挂载（认「研伴 · 认知层」这句标题，不是"页面上有没有输入框"）且第一轮（反问）跑完。
//  G2 计数条出现且**画在屏幕上**（offsetParent 非空），不是只在 DOM 里。
//  G3 这一行有七格（Companion.tsx:745-753 现读：轮 183 之后又加了「检索耗时 ms」）。
//  G4 反问轮逐格对账：meta 给 null 的显示「未记录」而不是 0，且 null 格数 ≥4（B1③ 的界面那一半）。
//  G5 放行轮：七格文本 == 页面真收到的 meta.evidence_basis（逐格，不拿 DOM 给自己作证）。
//  G6 meta 与 done 带的是同一份数（两条路同源）。
//  G7 放行轮六格 == 夹具写死的期望（6/4/1/2/1/5）+ 检索耗时那格后端确实给了数——第三腿，防"页面自己算了一套"。
//  G8 1280 档：documentElement 横向溢出 0。
//  G9 390 档：该行仍可见且横向溢出 0。
// 仪器故障台账（不改判据，只登记，免得下次又把这两条当产品结论）：
//  · 首跑导航到裸 `/`：App.tsx 的换页看 URL 参数，裸 `/` 落在欢迎页，欢迎页也有 input ⇒ 旧挂载判据假通过。
//  · 次跑按 textarea 找输入框：composer 是 <input placeholder="说说你想研究什么…">（Companion.tsx:1008）。
//  · 「发送」带 disabled={!input.trim()} ⇒ 填完值要等一次 React 渲染再点，否则点的是禁用态。
// 用法：node 输出/scripts/ui_verify_r195_basis.mjs --base http://127.0.0.1:8177 --port 9452 \
//         --outdir code/yanban/docs/screenshots --prefix r195
// 退出码：0 全绿｜2 连不上/没挂载/夹具不可达｜3 有判据不成立
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8177";
const cdpPort = argv.port || "9452";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r195";
const expectFile = argv.expect || path.join(path.dirname(fileURLToPath(import.meta.url)),
  "_r183_fixture_expect.json");
let fx;
try { fx = JSON.parse(readFileSync(expectFile, "utf8")); }
catch (e) { console.log(`判读：读不到夹具期望文件 ${expectFile}（${e.message}）⇒ RC=2`); process.exit(2); }

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r195basis-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1600", "about:blank"], { stdio: "ignore" });

let version = null;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); break; }
  catch { await sleep(500); }
}
if (!version) { console.log(`判读：连不上 CDP :${cdpPort} ⇒ RC=2`); edge.kill(); process.exit(2); }
const list0 = await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json();
const page = list0.find(t => t.type === "page");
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
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "✓" : "✗"} ${name}${detail ? "｜" + detail : ""}`);
  if (!ok) fails.push(name);
};

const BAR = `[data-testid="evidence-basis"]`;
const READ = `(() => {
  const s = document.querySelector('${BAR}');
  if (!s) return null;
  const cs = Array.from(s.children).slice(1);
  const cells = cs.map(el => {
    const txt = (el.textContent || "").replace(/^\\s*·\\s*/, "").trim();
    const i = txt.lastIndexOf(" ");
    return { label: txt.slice(0, i).trim(), raw: txt.slice(i + 1).trim() };
  });
  const r = s.getBoundingClientRect();
  return { cells, count: cs.length, vis: s.offsetParent !== null,
           top: Math.round(r.top), width: Math.round(r.width),
           overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })()`;

// 界面标签 == meta/done 里的字段名。来源是 Companion.tsx:745-753 现读（七格）。
// 首跑按轮 183 的六格判据跑 ⇒ 那是仪器过期（后来又加了「检索耗时 ms」），不是产品退化。
const CELLS = [["引擎返回", "search_engine_returned"], ["入库", "search_stored"],
  ["滤除", "off_topic_dropped"], ["查询串", "query_variants"], ["检索耗时 ms", "search_ms"],
  ["库内 PDF", "library_pdfs"], ["库内摘要", "library_abstracts"]];
// 逐格对账：后端给 null ⇒ 屏上必须「未记录」；给数 ⇒ 屏上必须是那个数。前端不许自己算、不许抄常量。
const agree = (strip, basis) => !!strip && !!basis && strip.cells.length === CELLS.length &&
  CELLS.every(([label, key]) => {
    const c = strip.cells.find(x => x.label === label);
    if (!c) return false;
    const v = basis[key];
    return v === null || v === undefined ? c.raw === "未记录" : c.raw === String(v);
  });

const CAPTURE = `(() => {
  window.__basisSeen = [];
  const of = window.fetch;
  window.fetch = async (...a) => {
    const res = await of(...a);
    try {
      const u = String((a[0] && a[0].url) || a[0] || "");
      if (u.indexOf("/chat/stream") >= 0) {
        const cl = res.clone();
        (async () => {
          const t = await cl.text();
          for (const line of t.split("\\n")) {
            const s = line.trim();
            if (s.indexOf("data:") !== 0) continue;
            try { const d = JSON.parse(s.slice(5).trim());
                  if (d && d.evidence_basis) window.__basisSeen.push(d.evidence_basis); } catch (e) {}
          }
        })();
      }
    } catch (e) {}
    return res;
  };
  return 1; })()`;

async function say(text) {
  // 输入框是 <input placeholder="说说你想研究什么…">（Companion.tsx:1008），不是 textarea：
  // 按 placeholder 认它，才不会抓到「拟定深度搜寻」卡里的年份框或右栏搜索框。
  const typed = await ev(`(() => { const ta = document.querySelector('input[placeholder="说说你想研究什么…"]');
    if (!ta) return 'no-composer';
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(ta, ${JSON.stringify(text)});
    ta.dispatchEvent(new Event('input', { bubbles: true })); return 'typed'; })()`);
  if (typed !== "typed") return { ok: false, why: typed };
  // 「发送」带 disabled={!input.trim()}：React 要先把这次 state 更新画出来，按钮才可点。
  await sleep(300);
  const sent = await ev(`(() => { const b = Array.from(document.querySelectorAll('button'))
      .find(x => (x.textContent || '').trim() === '发送');
    if (!b) return 'no-send-button';
    if (b.disabled) return 'send-disabled';
    b.click(); return 'clicked'; })()`);
  if (sent !== "clicked") return { ok: false, why: sent };
  for (let i = 0; i < 40; i++) {
    await sleep(1000);
    const seen = await ev(`window.__basisSeen.length`);
    const s = await ev(READ);
    if (s && seen > 0) return { ok: true, why: "ok" };
  }
  return { ok: false, why: `clicked 但 40s 内没抓到（__basisSeen=${await ev(`window.__basisSeen.length`)} 计数条=${(await ev(READ)) ? "有" : "无"}）` };
}

async function shoot(tag, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  const r = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const f = path.join(outdir, `${prefix}_${tag}.png`);
  writeFileSync(f, Buffer.from(r.data, "base64"));
  return `${f}（${statSync(f).size} B）`;
}

await send("Page.enable"); await send("Runtime.enable");
// 🔴 必须带 ?page=companion：App.tsx 的侧栏换页由 URL 参数决定，裸 "/" 落在欢迎页上。
// 首跑就是这样被判红的：那时页面确实"挂载"了（欢迎页也有 input），但对话区根本没出来，
// 计数条与 /chat/stream 都是 null——那是仪器的错，不是产品的错。
await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  // 挂载判据认的是这一页的标题，不是"有没有输入框"（后者会把欢迎页误判成已挂载）
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span,p,h1,h2,h3"))
    .find(d => (d.textContent || "").trim() === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：对话页没挂载 ⇒ RC=2"); edge.kill(); ws.close(); process.exit(2); }
await ev(CAPTURE);

const VAGUE = "在吗，我有件事想请教";
const RICH = "我们实验室在做光伏功率预测，我想找一个还没人做的点";

const okA = await say(VAGUE);
const seenA = await ev(`window.__basisSeen[0] || null`);
const stripA = await ev(READ);
check("G1 第一轮（反问）跑完且计数条读得到", okA.ok && !!stripA, `发送=${okA.why} strip=${stripA ? "有" : "null"}`);
check("G2 计数条画在屏幕上（offsetParent 非空）", !!stripA && stripA.vis === true,
  stripA ? `vis=${stripA.vis} top=${stripA.top}` : "没读到");
check("G3 这一行有七格", !!stripA && stripA.count === 7, stripA ? `count=${stripA.count}` : "");
const nullsA = seenA ? Object.values(seenA).filter(v => v === null).length : -1;
const unrec = stripA ? stripA.cells.filter(c => c.raw === "未记录").length : 0;
check("G4 反问轮逐格对账：meta 给 null 的显示「未记录」、给数的显示该数（且 null ≥4）",
  agree(stripA, seenA) && nullsA >= 4 && unrec === nullsA,
  `meta null=${nullsA} 屏上「未记录」=${unrec} 逐格=${stripA ? stripA.cells.map(c => `${c.label}=${c.raw}`).join(" ") : "无"}`);
await shoot("clarify", 1280, 1600);

await ev(`window.__basisSeen = []; 1`);
const okB = await say(RICH);
const seenB = await ev(`window.__basisSeen[0] || null`);
const seenDone = await ev(`window.__basisSeen[1] || null`);
const stripB = await ev(READ);
check("G5 放行轮：七格文本逐个等于页面真收到的 meta.evidence_basis", agree(stripB, seenB),
  stripB ? stripB.cells.map(c => `${c.label}=${c.raw}`).join(" ") : `没读到（发送=${okB.why}）`);
check("G6 meta 与 done 带的是同一份数（两条路同源）",
  !!seenB && !!seenDone && JSON.stringify(seenB) === JSON.stringify(seenDone),
  `meta=${JSON.stringify(seenB)} done=${JSON.stringify(seenDone)}`);
const want = fx.expect.rich;
const WANT_KEY = { "引擎返回": "search_engine_returned", "入库": "search_stored", "滤除": "off_topic_dropped",
  "查询串": "query_variants", "库内 PDF": "library_pdfs", "库内摘要": "library_abstracts" };
check("G7 放行轮 == 夹具写死的期望（6/4/1/2/1/5），且检索耗时那格后端给了数", (() => {
  if (!stripB) return false;
  const six = Object.entries(WANT_KEY).every(([label, key]) => {
    const c = stripB.cells.find(x => x.label === label);
    return !!c && c.raw === String(want[key]);
  });
  const ms = stripB.cells.find(x => x.label === "检索耗时 ms");
  return six && !!ms && typeof seenB.search_ms === "number" && ms.raw === String(seenB.search_ms);
})(), stripB ? stripB.cells.map(c => `${c.label}=${c.raw}`).join(" ") : "");
check("G8 1280 档横向溢出 0", !!stripB && stripB.overflowX === 0, `overflowX=${stripB ? stripB.overflowX : "?"}`);
await shoot("rich", 1280, 1600);

await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await sleep(700);
const narrow = await ev(READ);
check("G9 390 档：该行仍可见且横向溢出 0", !!narrow && narrow.vis === true && narrow.overflowX === 0,
  narrow ? `vis=${narrow.vis} 溢出=${narrow.overflowX} 宽=${narrow.width}` : "没读到");
const shot390 = await shoot("narrow390", 390, 844);

console.log("  图：", shot390);
console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
edge.kill(); ws.close();
process.exit(fails.length ? 3 : 0);
