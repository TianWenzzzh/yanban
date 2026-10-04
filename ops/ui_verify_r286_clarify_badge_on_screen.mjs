// 轮 286 呈现面：反问轮（kind=clarify）里那颗点不出的角标，**屏上到底印了哪句话**（未决 56 的处置③）。
//
// 为什么要这一跑：轮 285 只读量到 clarify 全库 736 行里 36 行带角标、其中 25 行现读点不出（编号超出该项目
// papers 条数 ⇒ `router.py:384-385` 抛 404）。但「学生点了之后看见什么」至今只有代码路径推论
// （`Companion.tsx:678-679` 的 `.catch` 落 true_gap ⇒ `:1314` 印「这句目前没有文献支撑」）——那是〔推断〕。
// 本轮把它量成〔实测〕。夹具服务＝`输出/scripts/ui_clarify_badge_server_r286.py`：只换回复文本与检索返回，
// `/cite/context`、闸门链、Markdown 渲染全照跑；库指临时目录 ⇒ 不碰被跟踪的 data/yanban.db。零配额、零模型调用。
//
// 预登记判据（跑之前写死；红了只能改**测量**并把理由追加在这里，判据实质不许放宽）
//   K0 不碰浏览器的自检（spawn 之前）：宽度只允 390／1280；--handoff 路径在场；两个图名都不存在；
//      服务可达（GET / 拿到 HTML）。任一不过 ⇒ RC=2（仪器/夹具坏了，不产产品结论）。
//   K1 角标在场自证：两轮正文里都数得到 `a[href^="#paper-"]`，且反问轮那颗是 `#paper-1`
//      （拿不到 ⇒ 渲染没照跑，RC=2，不读屏）。
//   K2 两态自证（**先读后端再读屏，两态各在自己的时刻读**）：点之前用 fetch 直调 `/cite/context`——
//      反问轮那颗必须 404、交付轮那颗必须 200；再看 handoff 里产品自己落的 `paper_count`：0 与 ≥1。
//      不齐 ⇒ RC=2（"点不出"这个前提没造出来，屏上读到什么都不能归因给它）。
//      🔴 顺序原因（读码即得，不必等它咬）：交付轮检索之后项目里就有 1 篇了，若把两态探测都留到最后，
//      回头探反问轮那颗会变 200——"点不出"这一态就消失了。故两态各在自己的时刻读。
//   K3 核心读数（申报式）：点反问轮那颗角标，**逐字摘录**屏上那格的 `data-testid` 与 innerText。
//      判线：面板压根不出现、或出现但 innerText 去空白后为空 ⇒ RC=3（产品红：点了却一个字都没告诉学生）。
//   K4 正向对照：交付轮那颗点出来的面板 innerText 必须非空且**不等于** K3 那句；两轮逐字相同 ⇒ RC=2
//      （这条通道分不出"有依据/没依据"两种状态，K3 的读数就没有意义）。
//   K5 两把尺不合并（§0.10）：K2 是后端状态码、K3 是屏上文案，各自申报，不合成一句"兜底正确率"；
//      屏面判据只用 testid＋innerText，不借 `mentor.violations` 任何键。
//   RC 语义：0＝两态齐且 K3 有可出示文案／2＝仪器或夹具坏了（不产产品结论）／3＝产品红（点了没话说）。
//   🔴 本轮实测中改过的**测量**（判据实质一字未动，都是"消息到底发出去了没有"这一类接线洞）：
//      ① 首跑 K0 判 RC=2：夹具的 handoff 线程在产品惰性建库之前就 `mode=ro` 打开了不存在的文件
//         （容器侧 dump_error.txt＝OperationalError('unable to open database file')）⇒ 改夹具（空库照常写 rounds: []）。
//      ② 第二跑崩在 `rounds[0].paper_count`（TypeError，RC=1＝node 自己退出，不在申报语义里）：
//         真因是 `Page.navigate` 打到 `/` 而不是 SPA 的 `/?page=companion`——那一页有输入框但没有"发送"，
//         消息根本没发出去，handoff 于是 0 轮。故补 K0c「发送按钮真的点到了」＋K0d「handoff 里真的落了这一轮」，
//         两者任一不过都归 RC=2（仪器没把话递到产品面前，屏上读到什么都不能归因）。
//         （同族教训已在记忆里：屏面仪器必须先自证"消息发出去了"。）
//      ③ 第三跑 K0b 判红（typed=null）：聊天框那个 `<input>` **没有 type 属性** ⇒ `input[type="text"]` 选不到它。
//         换成 r246 实测过的通道（从「发送」按钮往上 5 层找输入控件＋按钮 disabled 翻可用才算接上），
//         代码就在下面 TYPE_SEND 处，理由写在那儿。
//   天花板（写死）：① 反问轮那句回复文本是**夹具**（真线上那 25 行的原句本轮没取；本轮问的是"这格印什么文案"，
//   文案出自前端代码不是库里的句子）；② 本地服务档≠线上部署档，本轮没碰线上、也不声称线上已验；
//   ③ 图必须亲眼看，没看就写未看；④ 只量这一支，不改闸门（未决 56 的①②仍等拍板）。
import { existsSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const die = m => { console.log(`判读：${m} ⇒ RC=2（仪器/夹具侧，不产产品结论）`); process.exit(2); };
const base = argv.base || "http://127.0.0.1:8286";
const cdpPort = argv.port || "9826";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "轮286角标兜底";
const WIDTH = parseInt(argv.width || "1280", 10);
const HEIGHT = 1400;
const ROOT = "E:/AIC智能体迁移包";
const HANDOFF = argv.handoff;
const CLARIFY_TEXT = "在吗，我有件事想请教";
const DELIVER_TEXT = "我想做图异常检测，聚焦 public graph anomaly benchmarks 上的无标签方法，要近 2 年的英文文献，别给我综述";
const CLAIM = "这篇给 spectral outlier scoring";

// ---- K0 ----
{
  const bad = [];
  if (WIDTH !== 390 && WIDTH !== 1280) bad.push(`宽度只允 390／1280，收到 ${WIDTH}`);
  if (!HANDOFF) bad.push("缺 --handoff（夹具服务启动时打印的那个路径）");
  else if (!existsSync(HANDOFF)) bad.push(`handoff 不在盘上：${HANDOFF}`);
  for (const f of ["clarify", "deliver"])
    if (existsSync(path.join(ROOT, outdir, `${prefix}_${f}_${WIDTH}.png`))) bad.push(`图名已存在会覆盖旧图：${f}_${WIDTH}.png`);
  if (bad.length) die(`K0 不过：${bad.join("；")}`);
  console.log("✓ K0 纯字符串自检（宽度／handoff／不覆盖旧图）在 spawn 之前过了");
}
const readHandoff = () => JSON.parse(readFileSync(HANDOFF, "utf-8"));
let HH = readHandoff();
if (!Array.isArray(HH.rounds)) die(`K0 handoff 里没有 rounds 数组：${JSON.stringify(Object.keys(HH))}`);
if (HH.rounds.length !== 0) die(`K0 起手时 handoff 里已有 ${HH.rounds.length} 轮 ⇒ 服务是复用的旧库，本轮读数会串台`);
console.log(`  handoff 起手为空（新临时库）：db=${HH.db}｜检索桩调用=${HH.search_calls}`);

const probe = async pid => {
  // 🔴 路由前缀从代码现读：router.py:20 `prefix="/companion"`、Companion.tsx:71 `const API = "/companion"`、
  //    :669 `fetch(`${API}/cite/context`)`。首跑我没带前缀，POST 到 `/cite/context` 被 leader.py:380 的
  //    StaticFiles 挂载接住回了 **405**（＝方法不对，不是产品说"点不出"）——那种 404/200 才有意义。
  const r = await fetch(`${base}/companion/cite/context`, {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ project_id: pid, claim: CLAIM, paper_index: 1 }),
  });
  let status = null; try { status = (await r.json()).status; } catch { status = null; }
  return { code: r.status, status };
};

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) die("找不到 Edge");
const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r286-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`, `--user-data-dir=${profile}`,
  "--disable-gpu", "--hide-scrollbars", "--no-first-run", `--window-size=${WIDTH},${HEIGHT}`, "about:blank"],
  { stdio: "ignore" });
let version = null;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); break; } catch { await sleep(500); }
}
if (!version) { console.log(`判读：连不上 CDP :${cdpPort} ⇒ RC=2`); edge.kill(); process.exit(2); }
const list = await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json();
const ws = new WebSocket(list.find(t => t.type === "page").webSocketDebuggerUrl);
let id = 0; const pending = new Map();
const send = (method, params = {}) => new Promise((res, rej) => {
  const mid = ++id; pending.set(mid, { res, rej }); ws.send(JSON.stringify({ id: mid, method, params }));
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
const check = (name, ok, detail = "") => { console.log(`${ok ? "✓" : "🔴"} ${name}${detail ? `｜${detail}` : ""}`); if (!ok) fails.push(name); };
const shot = async name => {
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  const p = path.join(ROOT, outdir, `${prefix}_${name}_${WIDTH}.png`);
  writeFileSync(p, Buffer.from(data, "base64"));
  return p;
};
// 🔴 聊天框那个 `<input>` 没有 type 属性（Companion.tsx:1021）⇒ `input[type="text"]` 选不到它（本轮实测踩过）。
//    通道＝先认「发送」按钮再往上 5 层找输入控件（Companion.tsx:1034 是 `disabled={!input.trim()}`，
//    所以「按钮由 disabled 翻成可用」就是接线自证）。
const TYPE_SEND = t => `(() => { const btn = Array.from(document.querySelectorAll("button"))`
  + `.find(x => x.textContent.trim() === "发送");`
  + ` if (!btn) return { err: "没有发送按钮（可能还在出字＝按钮是「停止」）" };`
  + ` const wasDisabled = btn.disabled;`
  + ` let host = btn.parentElement, box = null;`
  + ` for (let up = 0; up < 5 && host && !box; up++, host = host.parentElement) box = host.querySelector("input,textarea");`
  + ` if (!box) return { err: "发送按钮附近 5 层内没有输入控件", wasDisabled };`
  + ` box.focus();`
  + ` const proto = box.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;`
  + ` Object.getOwnPropertyDescriptor(proto, "value").set.call(box, ${JSON.stringify(t)});`
  + ` box.dispatchEvent(new Event("input", { bubbles: true }));`
  + ` return { tag: box.tagName, value: box.value, want: ${JSON.stringify(t)}, wasDisabled, nowDisabled: btn.disabled }; })()`;
const wireOk = x => !!x && !x.err && x.value === x.want && x.wasDisabled === true && x.nowDisabled === false;
const CLICK_SEND = `(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");`
  + ` if (b) b.click(); return !!b; })()`;
const DONE = `!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`;
const BADGES = `(() => Array.from(document.querySelectorAll('a[href^="#paper-"]')).map(a => a.getAttribute("href")))()`;
// K1 判红时要有东西可看：屏上到底有没有那颗 `[1]`（纯文本形态）、页面上任何 <a> 长什么样。
// 🔴 这条不是放宽判据，是给「锚点没渲出来」这个读数补一个可出示的成因面。
const DIAG = `(() => ({ all: Array.from(document.querySelectorAll("a")).map(a => a.getAttribute("href")).slice(0, 20),`
  + ` withBracket: (document.body.innerText.match(/\\[[0-9]{1,2}\\]/g) || []).slice(0, 10),`
  + ` bubbles: document.querySelectorAll("[class*=rounded-2xl]").length }))()`;
const CLICK_BADGE = `(() => { const a = Array.from(document.querySelectorAll('a[href="#paper-1"]'));`
  + ` if (a.length) a[a.length - 1].click(); return a.length; })()`;
const PANEL = `(() => { const d = document.querySelector('[data-testid^="cite-"]');`
  + ` return d ? {testid: d.getAttribute("data-testid"), text: (d.innerText || "").trim()} : null; })()`;
const waitRounds = async n => {
  for (let i = 0; i < 60; i++) { const h = readHandoff(); if (h.rounds.length >= n) return h; await sleep(500); }
  return readHandoff();
};

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
await sleep(3500);
await send("Emulation.setDeviceMetricsOverride", { width: WIDTH, height: HEIGHT, deviceScaleFactor: 1, mobile: false });
const typed = await ev(TYPE_SEND(CLARIFY_TEXT));
check("K0b 聊天框接线（值写得进去，且「发送」由 disabled 翻成可用）", wireOk(typed), JSON.stringify(typed));
const clicked = await ev(CLICK_SEND);
check("K0c 「发送」按钮真的找到并点到了（消息发得出去）", clicked === true, `ev 返回=${JSON.stringify(clicked)}`);
if (fails.length) { edge.kill(); die("K0b/K0c 没接上线，后面的读数都不可信：" + fails.join("；")); }
for (let i = 0; i < 80; i++) { if (await ev(DONE)) break; await sleep(500); }
HH = await waitRounds(1);
if (HH.rounds.length < 1) {
  edge.kill();
  die(`K0d 第一轮之后 handoff 仍是 ${HH.rounds.length} 轮＝产品侧一行 assistant 都没落库（检索桩调用=${HH.search_calls}）`);
}
const R1 = HH.rounds[0];
const b1 = await ev(BADGES);
const d1 = await ev(DIAG);
check("K1 反问轮正文里有可点的角标锚点", b1.includes("#paper-1"),
  `href=${JSON.stringify(b1)}｜屏上 [n] 文本=${JSON.stringify(d1.withBracket)}｜全部 <a>=${JSON.stringify(d1.all)}｜气泡数=${d1.bubbles}`);
check("K2a 反问轮的产品自己那格 paper_count 是 0（前提：本轮零依据）", R1.paper_count === 0,
  `kind=${R1.kind} paper_count=${R1.paper_count}`);
if (R1.kind !== "clarify") fails.push(`K2a 第一轮没被判成 clarify（实=${R1.kind}）`);
const B1 = await probe(R1.pid);
console.log(`  K2 后端（各自时刻读）：反问轮那颗 HTTP=${B1.code}／status=${B1.status}`);
if (B1.code === 405 || B1.code === 422) { edge.kill(); die(`K2 探测没打到产品那条路由（HTTP=${B1.code}）＝通道错了，不能读成"点不出"`); }
if (fails.length) { edge.kill(); die(fails.join("；")); }
await ev(CLICK_BADGE);
await sleep(1500);
const panel1 = await ev(PANEL);
const shot1 = await shot("clarify");
console.log(`  K3 反问轮点 [1] 之后屏上那格：testid=${JSON.stringify(panel1 && panel1.testid)}｜innerText=${JSON.stringify(panel1 && panel1.text)}`);

const typed2 = await ev(TYPE_SEND(DELIVER_TEXT));
check("K0b 交付轮聊天框同样接线（值写进去且按钮翻可用）", wireOk(typed2), JSON.stringify(typed2));
if (await ev(CLICK_SEND) !== true) { edge.kill(); die("K0c 第二轮的「发送」按钮没点到"); }
for (let i = 0; i < 120; i++) { if (await ev(DONE)) break; await sleep(500); }
HH = await waitRounds(2);
if (HH.rounds.length < 2) {
  edge.kill();
  die(`K0d 第二轮之后 handoff 只有 ${HH.rounds.length} 轮＝交付轮没落库（检索桩调用=${HH.search_calls}）`);
}
const R2 = HH.rounds[1];
const b2 = await ev(BADGES);
check("K1 交付轮也有角标锚点", b2.includes("#paper-1"), `href=${JSON.stringify(b2)}`);
const B2 = await probe(R2.pid);
console.log(`  K2 后端：交付轮那颗 HTTP=${B2.code}／status=${B2.status}`);
await ev(CLICK_BADGE);
await sleep(1500);
const panel2 = await ev(PANEL);
const shot2 = await shot("deliver");
console.log(`  K4 交付轮点 [1] 之后屏上那格：testid=${JSON.stringify(panel2 && panel2.testid)}｜innerText=${JSON.stringify(panel2 && panel2.text)}`);

// ---- 判据收口 ----
check("K2b 两态后端差别成立（反问轮 404／交付轮 200）", B1.code === 404 && B2.code === 200,
  `实得 ${B1.code}／${B2.code}`);
check("K2c 交付轮确实落了论文（paper_count ≥1）且这一轮被判成交付轮",
  R2.kind === "deliver" && Number(R2.paper_count) >= 1, `kind=${R2.kind} paper_count=${R2.paper_count}`);
check("K2d 反问轮真的没检索（检索桩只在交付轮被调 1 次）", HH.search_calls === 1, `实得 ${HH.search_calls}`);
check("K3 反问轮那格出现在屏上且有字（核心判线）", !!panel1 && panel1.text.length > 0,
  panel1 ? `testid=${panel1.testid} 字数=${panel1.text.length}` : "面板根本没出现");
check("K4 正向对照（交付轮那格非空且与反问轮那句逐字不同）",
  !!panel2 && panel2.text.length > 0 && !!panel1 && panel2.text !== panel1.text,
  panel2 ? `交付轮字数=${panel2.text.length}｜与反问轮同句=${panel2.text === (panel1 && panel1.text)}` : "面板没出现");
writeFileSync(path.join(ROOT, `输出/_scratch/r286_screen_${WIDTH}.json`),
  JSON.stringify({ WIDTH, backend: { clarify: B1, deliver: B2 }, rounds: HH.rounds, search_calls: HH.search_calls,
    badges: { round1: b1, round2: b2 }, panel: { clarify: panel1, deliver: panel2 }, shots: [shot1, shot2], fails },
    null, 2), "utf-8");
edge.kill();
const instrumentFail = fails.filter(f => !f.startsWith("K3 "));
if (instrumentFail.length) { console.log(`判读：仪器/夹具侧没过（${instrumentFail.join("；")}）⇒ RC=2（不产产品结论）`); process.exit(2); }
if (!panel1 || panel1.text.length === 0) {
  console.log(`判读：🔴 产品红——学生点了点不出的角标，屏上没有任何一句解释 ⇒ RC=3（图 ${shot1}）`);
  process.exit(3);
}
console.log(`判读：两态齐（后端 ${B1.code}/${B2.code}）；反问轮屏上逐字=${JSON.stringify(panel1.text)}｜`
  + `交付轮逐字前 60=${JSON.stringify(panel2.text.slice(0, 60))}；图 ${shot1} ＋ ${shot2} ⇒ RC=0`);
process.exit(0);
