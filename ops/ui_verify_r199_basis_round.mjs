// 轮 199：计数条的「这一轮」语义——勾掉检索那一轮，屏上不许摆上一轮的数（CDP 目视取证）。
//
// 为什么要出这张图：轮 198 只看了 r187 那张老图就起疑，轮 199 用只读探针坐实并改了后端
// （dialogue_manager.evidence_basis 按 turn 级标记决定那五个轮级读数给不给）。
// 后端改动没动渲染代码，但**画面上那一行的读数变了** ⇒ 必须亲眼看一次（最高指令 8）。
//
// 判据（跑前写死，跑完不改判据只改仪器）：
//  H1 三轮跑完且计数条读得到、恰好七格。
//  H2 正向对照：放行轮那五格显示的是数字且逐格 == 页面真收到的 meta.evidence_basis。
//     ——这条是整个仪器的地基：没有"看得见数"的对照，后面那句"未记录"可能只是根本没读到。
//  H2c 对照：真查过那一轮屏上**没有** note-strip-declined（那枚徽章只属于勾掉的那一轮）。
//  H3 勾选那颗控件是产品自己摆的：data-testid 前缀 step-decline-、文字含「本轮不检索」，勾上之后 checked=true。
//  H4 这一轮的请求体真的带 no_search=true（从浏览器 fetch 的第二个参数抓，不靠我猜）。
//  H5 勾掉那一轮：五格轮级读数全部「未记录」，且逐格**不等于**放行轮那几个数（缺陷的直接判据）。
//  H6 屏上那颗 note-strip-declined 可见、文案含「没有文献依据」，且它的 title 逐字等于这一轮 SSE 的 search_note
//     （🔴 首跑判据写错了：我按后端那句「本轮没有文献依据」去屏上找，而产品画的是自己那句用户向措辞，
//        后端原句只进 title ⇒ 那是仪器的假设错，不是产品少了提示；改判据时顺手把它升级成"title==本轮后端那句"）。
//  H7 库内两格仍是整数且等于放行轮的值（项目级读数不被抹掉）。
//  H8 meta 侧对账：这一轮 meta.evidence_basis 五个轮级键为 null、两格为整数（不拿 DOM 给自己作证）。
//  H9 1280 档横向溢出 0，图 r199_declined_1280.png。
//  H10 390 档该行仍可见且横向溢出 0，图 r199_declined_390.png。
//
// 用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_basis_fixture_server_r183.py 8191
//      node 输出/scripts/ui_verify_r199_basis_round.mjs --base http://127.0.0.1:8191 --port 9461 \
//           --outdir code/yanban/docs/screenshots --prefix r199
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
const base = argv.base || "http://127.0.0.1:8191";
const cdpPort = argv.port || "9461";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r199";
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
const profile = mkdtempSync(path.join(tmpdir(), "r199basis-"));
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

// 七格：Companion.tsx 现读（轮 183 之后加了「检索耗时 ms」那一格，见 ui_verify_r195_basis.mjs:108 的同源清单）
const ROUND_KEYS = ["search_engine_returned", "search_stored", "off_topic_dropped",
  "query_variants", "search_ms"];
const LIB_KEYS = ["library_pdfs", "library_abstracts"];
const CELLS = [["引擎返回", "search_engine_returned"], ["入库", "search_stored"],
  ["滤除", "off_topic_dropped"], ["查询串", "query_variants"], ["检索耗时 ms", "search_ms"],
  ["库内 PDF", "library_pdfs"], ["库内摘要", "library_abstracts"]];
const cellOf = strip => Object.fromEntries(CELLS.map(([label, key]) =>
  [key, strip ? (strip.cells.find(c => c.label === label) || {}).raw : undefined]));
const oneLine = strip => strip ? strip.cells.map(c => `${c.label}=${c.raw}`).join(" ") : "没读到";

// 同时抓三样：响应里的 evidence_basis、这轮的 search_note，与**发出去的请求体**（H4 要证明勾的是这一轮）
const CAPTURE = `(() => {
  window.__basisSeen = [];
  window.__notes = [];
  window.__bodies = [];
  const of = window.fetch;
  window.fetch = async (...a) => {
    const reqBody = a[1] && a[1].body;
    try {
      const u = String((a[0] && a[0].url) || a[0] || "");
      if (u.indexOf("/chat/stream") >= 0 && typeof reqBody === "string") {
        window.__bodies.push(JSON.parse(reqBody));
      }
      const res = await of(...a);
      if (u.indexOf("/chat/stream") >= 0) {
        const cl = res.clone();
        (async () => {
          const t = await cl.text();
          for (const line of t.split("\\n")) {
            const s = line.trim();
            if (s.indexOf("data:") !== 0) continue;
            try { const d = JSON.parse(s.slice(5).trim());
                  if (d && d.evidence_basis) window.__basisSeen.push(d.evidence_basis);
                  if (d && d.search_note) window.__notes.push(String(d.search_note)); } catch (e) {}
          }
        })();
      }
      return res;
    } catch (e) { return of(...a); }
  };
  return 1; })()`;

const NO_SEARCH_LABEL = "本轮不检索";

async function say(text, decline) {
  await ev(`window.__basisSeen = []; window.__bodies = []; window.__notes = []; 1`);
  let tick = "not-requested";
  if (decline) {
    tick = await ev(`(() => {
      const lb = document.querySelector('[data-testid^="step-decline-"]');
      if (!lb) return 'no-decline-control';
      const cb = lb.querySelector('input[type=checkbox]');
      if (!cb) return 'no-checkbox';
      const label = (lb.textContent || '').trim();
      if (!cb.checked) cb.click();
      return label; })()`);
    await sleep(300);
    const state = await ev(`(() => { const lb = document.querySelector('[data-testid^="step-decline-"]');
      const cb = lb && lb.querySelector('input[type=checkbox]');
      return cb ? { checked: cb.checked, label: (lb.textContent || '').trim() } : null; })()`);
    if (!state || state.checked !== true) return { ok: false, why: `勾选没生效（${JSON.stringify(state)}）` };
    tick = JSON.stringify(state);
  }
  const typed = await ev(`(() => { const ta = document.querySelector('input[placeholder="说说你想研究什么…"]');
    if (!ta) return 'no-composer';
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(ta, ${JSON.stringify(text)});
    ta.dispatchEvent(new Event('input', { bubbles: true })); return 'typed'; })()`);
  if (typed !== "typed") return { ok: false, why: typed };
  await sleep(300);  // 发送按钮 disabled={!input.trim()}：要等 React 把这次 state 画出来
  const sent = await ev(`(() => { const b = Array.from(document.querySelectorAll('button'))
      .find(x => (x.textContent || '').trim() === '发送');
    if (!b) return 'no-send-button';
    if (b.disabled) return 'send-disabled';
    b.click(); return 'clicked'; })()`);
  if (sent !== "clicked") return { ok: false, why: sent };
  for (let i = 0; i < 45; i++) {
    await sleep(1000);
    const seen = await ev(`window.__basisSeen.length`);
    const s = await ev(READ);
    if (s && seen > 0) return { ok: true, why: tick, strip: s };
  }
  return { ok: false, why: `clicked 但 45s 内没抓到（__basisSeen=${await ev("window.__basisSeen.length")} 计数条=${(await ev(READ)) ? "有" : "无"}）` };
}

// 助手条：除计数条之外，还要确认那条「你勾掉了检索」的提示**画在屏幕上**。
// 🔴 首跑（判读 RC=3）我在屏上找的是后端那句「本轮没有文献依据」——产品画的不是那句：
//    Companion.tsx:818-822 摆的是一颗 data-testid="note-strip-declined" 的徽章，
//    可见文案是「这轮你勾掉了检索，下面的话没有文献依据」，后端那句原文只进 title。
//    所以判据改成：认那颗 testid + 它的可见文案含「没有文献依据」，并要求 title 逐字等于**这一轮**SSE 里的 search_note
//    ——这比"某句文案在场"更强：它证明这颗徽章由本轮后端驱动，不是前端写死的字符串。
const STRIP = `(() => {
  const el = document.querySelector('[data-testid="note-strip-declined"]');
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { text: (el.textContent || '').trim(), title: el.getAttribute('title') || '',
           vis: el.offsetParent !== null, top: Math.round(r.top) }; })()`;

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
// 必须带 ?page=companion：App.tsx 的换页看 URL 参数，裸 "/" 落在欢迎页（轮 195 的仪器台账）
await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 25; i++) {
  await sleep(800);
  mounted = await ev(`!!Array.from(document.querySelectorAll("div,span,p,h1,h2,h3"))
    .find(d => (d.textContent || "").trim() === "研伴 · 认知层")`);
  if (mounted) break;
}
if (!mounted) { console.log("判读：对话页没挂载 ⇒ RC=2"); edge.kill(); ws.close(); process.exit(2); }
await ev(CAPTURE);

const VAGUE = "在吗，我有件事想请教";
const RICH = "我们实验室在做光伏功率预测，我想找一个还没人做的点";
const FOLLOWUP = "那在这个方向上，还没被人做过的点是什么？";

// 第一轮：反问（意图未成熟）。这一轮只为把项目建起来并把状态机推到可以检索的位置。
await say(VAGUE, false);

// 第二轮：放行轮 —— 正向对照
const r2 = await say(RICH, false);
const meta2 = await ev(`window.__basisSeen[0] || null`);
const body2 = await ev(`window.__bodies[0] || null`);
const strip2 = r2.strip || await ev(READ);
const c2 = cellOf(strip2);
const numOK = ROUND_KEYS.every(k => typeof (meta2 || {})[k] === "number" && c2[k] === String(meta2[k]));
check("H1 前两轮跑完、计数条七格且画在屏幕上",
  !!r2.strip && strip2.count === 7 && strip2.vis === true,
  `七格=${strip2 ? strip2.count : "?"} vis=${strip2 ? strip2.vis : "?"} 发送=${r2.ok ? "ok" : r2.why}`);
check("H2 正向对照：放行轮五格是数字且逐格 == meta.evidence_basis",
  !!meta2 && numOK && (body2 || {}).no_search === false,
  `${oneLine(strip2)}｜meta=${JSON.stringify(meta2)}｜body.no_search=${body2 && body2.no_search}`);
check("H2b 放行轮的夹具期望也对得上（6/4/1/2/1/5）",
  !!meta2 && CELLS.every(([label, key]) => label === "检索耗时 ms"
    ? typeof meta2[key] === "number"
    : meta2[key] === fx.expect.rich[key]),
  CELLS.filter(([, k]) => k !== "search_ms")
    .map(([l, k]) => `${l}=${meta2 ? meta2[k] : "?"}/${fx.expect.rich[k]}`).join(" "));

// 对照：真查过的那一轮**不许**挂「你勾掉了检索」那颗徽章，否则 H6 就不是这一轮独有的读数
const strip2note = await ev(STRIP);
check("H2c 放行轮屏上没有 note-strip-declined（那枚徽章只属于勾掉的那一轮）",
  strip2note === null, strip2note ? `竟然在：${strip2note.text}` : "不在（对）");

// 第三轮：同一项目、勾掉「本轮不检索」——本轮没有检索，那五个读数必须是"未记录"，
// 不许把上一轮的数摆在这一行上（这就是轮 199 修的那件事）。
const r3 = await say(FOLLOWUP, true);
const meta3 = await ev(`window.__basisSeen[0] || null`);
const body3 = await ev(`window.__bodies[0] || null`);
const strip3 = r3.strip || await ev(READ);
const c3 = cellOf(strip3);
check("H3 勾选那颗是产品摆的控件（testid + 文案 + checked）",
  r3.ok === true && /本轮不检索/.test(r3.why) && /"checked":true/.test(r3.why), r3.why);
check("H4 这一轮的请求体真的带 no_search=true",
  !!body3 && body3.no_search === true, JSON.stringify(body3));
check("H1b 第三轮跑完且计数条仍在（七格、可见）",
  !!r3.strip && strip3.count === 7 && strip3.vis === true,
  r3.ok ? oneLine(strip3) : `没读到（发送=${r3.why}）`);
const allUnrec = ROUND_KEYS.every(k => c3[k] === "未记录");
const differs = ROUND_KEYS.every(k => c3[k] !== c2[k]);
check("H5 勾掉那一轮：五格轮级读数全部「未记录」且逐格不等于放行轮那几个数",
  allUnrec && differs && strip3.count === 7,
  `未记录格=${ROUND_KEYS.filter(k => c3[k] === "未记录").length}/5 与放行轮不同=${differs}｜${oneLine(strip3)}`);
const strip3note = await ev(STRIP);
const note3 = await ev(`window.__notes[0] || null`);
check("H6 勾掉那一轮：屏上那颗 note-strip-declined 可见、说的是「没有文献依据」，且 title 逐字等于这一轮 SSE 的 search_note",
  !!strip3note && strip3note.vis === true && /没有文献依据/.test(strip3note.text)
  && !!note3 && strip3note.title === note3,
  strip3note ? `文案=${strip3note.text}｜title==search_note=${strip3note.title === note3}` : "那颗徽章不在屏上");
check("H7 库内两格仍是整数且等于放行轮的值（项目级读数不被抹掉）",
  LIB_KEYS.every(k => c3[k] === c2[k] && String(fx.expect.rich[k]) === c3[k]),
  LIB_KEYS.map(k => `${k}: 本轮=${c3[k]} 放行轮=${c2[k]} 期望=${fx.expect.rich[k]}`).join(" "));
check("H8 meta 侧对账：这一轮五个轮级键为 null、两格为整数（不拿 DOM 给自己作证）",
  !!meta3 && ROUND_KEYS.every(k => meta3[k] === null) && LIB_KEYS.every(k => typeof meta3[k] === "number"),
  JSON.stringify(meta3));
await shoot("declined", 1280, 1600);
check("H9 1280 档横向溢出 0", !!strip3 && strip3.overflowX === 0, `溢出=${strip3 ? strip3.overflowX : "?"}`);

await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await sleep(700);
const narrow = await ev(READ);
check("H10 390 档：该行仍可见且横向溢出 0，五格仍是「未记录」",
  !!narrow && narrow.vis === true && narrow.overflowX === 0 &&
  ROUND_KEYS.every(k => cellOf(narrow)[k] === "未记录"),
  narrow ? `vis=${narrow.vis} 溢出=${narrow.overflowX} 宽=${narrow.width}` : "没读到");
const shot390 = await shoot("declined390", 390, 844);

console.log("  图：", shot390);
console.log(fails.length ? `判读：${fails.length} 条不成立 ⇒ RC=3（${fails.join(" / ")}）` : "判读：全绿 ⇒ RC=0");
edge.kill(); ws.close();
process.exit(fails.length ? 3 : 0);
