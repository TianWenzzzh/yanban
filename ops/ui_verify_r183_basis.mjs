// 轮 183 B1 证据底座计数条的目视验收（CDP 无头 Edge，沿 ui_verify_r167.mjs 的工装）。
//
// 三方对账：DOM 上读到的六个数 == 页面真收到的 meta.evidence_basis == 夹具写死的期望值。
// 只看 DOM 文本层不算验收：这一条要同时拿几何读数（可见、不横向溢出）与图。
// 用法：node 输出/scripts/ui_verify_r183_basis.mjs --base http://127.0.0.1:8163 --port 9441 \
//         --outdir code/yanban/docs/screenshots --prefix r183
// 退出码：0 = 判据全绿且出图；2 = 连不上/没挂载/夹具不可达；3 = 有判据不成立（读数作废，不报喜）
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8163";
const cdpPort = argv.port || "9441";
const outdir = argv.outdir || "code/yanban/docs/screenshots";

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

// 期望值由夹具服务启动时写成文件（leader.py 末尾把 dist 挂在 "/" 上，后加的 API 路由会被静态目录吃掉）
const expectFile = argv.expect || path.join(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")),
  "_r183_fixture_expect.json");
let fx;
try {
  fx = JSON.parse(readFileSync(expectFile, "utf8"));
} catch (e) {
  console.log(`判读：读不到夹具期望文件 ${expectFile}（${e.message}）⇒ RC=2`);
  process.exit(2);
}
console.log("夹具期望：", JSON.stringify(fx));

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r183profile-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1200", "about:blank"], { stdio: "ignore" });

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

// 在页面里截住 /chat/stream 的响应体，把 meta 与 done 的 evidence_basis 原样记下来：
// 判"前台是不是只渲染后端给的数"必须比对**同一次往返**里后端真发了什么，不能拿夹具当旁证。
const HOOK = `(() => {
  if (window.__basisHooked) return 1;
  window.__basisHooked = 1; window.__basisSeen = [];
  const orig = window.fetch.bind(window);
  window.fetch = async (...a) => {
    const r = await orig(...a);
    if (String(a[0]).includes("/chat/stream")) {
      const t = await r.clone().text();
      for (const line of t.split("\\n")) {
        if (line.startsWith("data:")) {
          try {
            const d = JSON.parse(line.slice(5).trim());
            if (d && d.evidence_basis) window.__basisSeen.push(d.evidence_basis);
          } catch { /* 非 JSON 的分片忽略 */ }
        }
      }
    }
    return r;
  };
  return 1; })()`;

// DOM 上那一行的读数：每个格子形如「· 引擎返回 6」或「· 引擎返回 未记录」
const READ_STRIP = `(() => {
  const s = document.querySelector('[data-testid="evidence-basis"]');
  if (!s) return null;
  const cs = Array.from(s.children).slice(1);
  const cells = cs.map(el => {
    const txt = (el.textContent || "").replace(/^\\s*·\\s*/, "").trim();
    const i = txt.lastIndexOf(" ");
    return { label: txt.slice(0, i).trim(), raw: txt.slice(i + 1).trim() };
  });
  const vis = s.offsetParent !== null;
  const r = s.getBoundingClientRect();
  return { cells, vis, top: Math.round(r.top), width: Math.round(r.width),
           count: cs.length, text: (s.innerText || "").replace(/\\s+/g, " ") }; })()`;

async function say(text) {
  await ev(`(() => {
    const ta = document.querySelector("textarea") || document.querySelector("input");
    const proto = ta.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(ta, ${JSON.stringify(text)});
    ta.dispatchEvent(new Event("input", { bubbles: true })); return 1; })()`);
  await sleep(200);
  await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
    if (b) b.click(); return 1; })()`);
  for (let i = 0; i < 30; i++) {
    await sleep(1000);
    const busy = await ev(`(() => Array.from(document.querySelectorAll("div,span"))
      .some(d => d.textContent === "研伴在想…"))()`);
    if (!busy) return true;
  }
  return false;
}

const cmp = (domCells, expectObj, seenBasis) => {
  const KEY = { "引擎返回": "search_engine_returned", "入库": "search_stored", "滤除": "off_topic_dropped",
    "查询串": "query_variants", "库内 PDF": "library_pdfs", "库内摘要": "library_abstracts" };
  const bad = [];
  for (const [label, key] of Object.entries(KEY)) {
    const cell = domCells.find(c => c.label === label);
    if (!cell) { bad.push(`格"${label}"没渲染出来`); continue; }
    const want = expectObj[key];
    const shown = cell.raw === "未记录" ? null : Number(cell.raw);
    if (shown !== want) bad.push(`"${label}" 图上=${cell.raw} 期望=${want === null ? "未记录" : want}`);
    if (seenBasis && seenBasis[key] !== want) bad.push(`后端 meta 给的 ${key}=${seenBasis[key]} 与夹具期望不一致`);
    if (cell.raw !== "未记录" && String(want) !== cell.raw) bad.push(`图上那格不是逐字打出的数：${cell.raw}`);
  }
  return bad;
};

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span")).find(d => d.textContent === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：应用没挂载 ⇒ RC=2"); edge.kill(); process.exit(2); }
await ev(HOOK);
check("夹具期望两个状态的六个数都齐", Object.keys(fx.expect.clarify).length === 6
  && Object.keys(fx.expect.rich).length === 6);

// ── 状态 A：反问轮（这一轮没检索，四个数不许被画成 0） ──
const VAGUE = "在吗，我有件事想请教";
const okA = await say(VAGUE);
check("第一轮（含糊句）跑完", okA);
let stripA = null;
for (let i = 0; i < 8; i++) { stripA = await ev(READ_STRIP); if (stripA) break; await sleep(600); }
check("对话区顶部出现了计数条这一行（可见，不随消息滚走）",
  !!stripA && stripA.vis && stripA.top >= 0, JSON.stringify(stripA && { vis: stripA.vis, top: stripA.top }));
check("这一行有六格", !!stripA && stripA.count === 6, stripA ? `count=${stripA.count}` : "无条");
const seenA = await ev("(window.__basisSeen || []).slice(-1)[0] || null");
const badA = stripA ? cmp(stripA.cells, fx.expect.clarify, seenA) : ["没读到计数条"];
check("反问轮：四个检索数显示「未记录」而不是 0", badA.length === 0, badA.join("；"));
console.log("  状态 A 图上原文：", stripA && stripA.text);
console.log("  状态 A 后端 meta：", JSON.stringify(seenA));
await shootWrap("clarify", 1280, 1200);

// ── 状态 B：放行轮（检索跑过，六个数都该是真数） ──
const RICH = "我们实验室在做光伏功率预测，我想找一个还没人做的点";
const okB = await say(RICH);
check("第二轮（放行句）跑完", okB);
await sleep(1200);
const stripB = await ev(READ_STRIP);
const seenB = await ev("(window.__basisSeen || []).slice(-1)[0] || null");
const doneB = await ev("(window.__basisSeen || [])[Math.max(0,(window.__basisSeen||[]).length-2)] || null");
const badB = stripB ? cmp(stripB.cells, fx.expect.rich, seenB) : ["没读到计数条"];
check("放行轮：六个数逐个与后端 meta 一致（6/4/1/2/1/5）", badB.length === 0, badB.join("；"));
check("meta 与 done 带的是同一份数（两条路同源）",
  !!seenB && !!doneB && JSON.stringify(doneB) === JSON.stringify(seenB),
  `done=${JSON.stringify(doneB)}`);
console.log("  状态 B 图上原文：", stripB && stripB.text);
console.log("  状态 B 后端 meta：", JSON.stringify(seenB));

// 图与几何同时取：窄屏这一行必须换行而不是把页面撑出横向滚动
for (const [name, w, h] of [["light", 1280, 1200], ["narrow390", 390, 900]]) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  const g = await ev(`(() => { const s = document.querySelector('[data-testid="evidence-basis"]');
    const de = document.documentElement;
    const r = s.getBoundingClientRect();
    return { vis: s.offsetParent !== null, top: Math.round(r.top), bottom: Math.round(r.bottom),
             width: Math.round(r.width), vw: window.innerWidth,
             overflowX: de.scrollWidth - window.innerWidth, lines: Math.round(r.height) }; })()`);
  check(`${name}：计数条可见且整行在视口内、页面零横向溢出`,
    g.vis && g.top >= 0 && g.width <= g.vw && g.overflowX <= 0, JSON.stringify(g));
  await shootWrap(`basis_${name}`, w, h);
}

async function shootWrap(name, w, h) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(700);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(outdir, { recursive: true });
  const file = path.join(outdir, `${argv.prefix || "r183"}_${name}.png`);
  writeFileSync(file, Buffer.from(data, "base64"));
  console.log(`  图：${file}（${statSync(file).size} B）`);
}

edge.kill();
if (fails.length) {
  console.log(`判读：${fails.length} 条判据不成立 ⇒ 读数作废（RC=3）：${fails.join("；")}`);
  process.exit(3);
}
console.log("判读：全部判据成立，图已落 docs/screenshots（RC=0）");
