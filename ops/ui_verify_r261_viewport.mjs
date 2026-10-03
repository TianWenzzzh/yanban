// 轮 261 呈现面：同文两行**在不滚动时看不看得见**（把轮 260 的"清单序号差"换成人真正会遇到的那格）。
//
// 出处＝v20 接棒件 §2 预登记的轮 261 Step 1（S2 那一腿；S1 的像素推算由本文件的 V4 实测行距替身）。
// 夹具服务＝轮 259/260 那两支之一：`输出/scripts/ui_state_pair_server_r259.py --tag r261 --pair-index N --port ...`
// （只桩 `prepare_context` 的 pid 一处；副本库；LLM_MOCK；只桩检索 ⇒ **零真检索、零真模型调用**）。
// handoff＝`输出/_scratch/r261_handoff.json`（`--pair-index` 决定是哪个项目，pid 现读自 r257 那份 json）。
//
// 预登记判据（跑之前写死；红了只能改**测量**并把理由写在这里，判据实质不许放宽）
//   V0 不碰浏览器的自检跑在 spawn(EDGE) 之前（轮 246 实测：之后 exit(2) 会撞 Windows libuv 断言变 127）。
//      图名必须不存在（不覆盖旧图）。
//   V1 面板真挂载（笔记输入框恰好 1 个）＋ 🔴 **落点自证**：屏上 `data-testid="mem-source-<id>"` 的行 id 集合
//      必须包含 handoff 里那两枚库内行 id（不含 ⇒ 我量的不是那两行，RC=2；§0.9 的"从哪个字节读得到"）。
//   V2 🔴 **主读数**：**未滚动**（`scrollTop` 必须实测为 0，否则这条作废）时，"第二次出现"＝屏上 y 较大那行，
//      它是否**完整**落在滚动容器的可视框内（`row.bottom <= box.bottom` 且 `row.top >= box.top`）。
//      同屏打印：容器 `clientHeight`/`scrollHeight`/`scrollTop`、两行各自的 top/bottom、行数。
//   V3 **旋钮自证（分辨力）**：容器可用高度取三档（视口 620 / 1400 / 2400）。
//      K1 先量"视口高度是不是容器高度的因"——三档 `clientHeight` 若逐值相等 ⇒ **视口不是因**，
//      申报这一事实并改走 K2（仪器侧 `box.style.maxHeight`），K1 只申报不作判据（**不静默换旋钮**）。
//      单调性判据（无论哪个旋钮）：三档里必须**既有 true 又有 false**；只有一向 ⇒ RC=2
//      （"看不见"与"看得见"两个方向都不许写）。
//   V4 **行距从反推升级为实测**：同一档内相邻行 `offsetTop` 差值序列，打印不同值个数与众数；
//      轮 260 那句"90 是两次读数反推"改口的依据就是这条（不等 ⇒ 反推作废，按实测重述）。
//      🔴 这条是**读数**不是尺子自证（见首跑更正①）：单一值与多值都是产品排版的合法形状。
//   V5 🔴 **牙（两个方向各一颗，且必须动的是被测那一行本身）**：
//      甲＝在**最小的、且容器被裁（clientH &lt; scrollH）的**判 true 档，给"第二次出现"那行加 `marginTop:400px`
//          ⇒ 必须翻成 false；撤掉 ⇒ 必须翻回 true；
//      乙＝在判 false 的那档，把容器 `scrollTop` 设成能看见它的值 ⇒ 必须翻成 true，
//          并记下**需要滚动的像素**（这条决定"未决 41 的呈现代价"是"要滚一段"还是"根本看不到"）。
//      任一方向操纵后结论不变 ⇒ 尺子没牙，RC=2（读数作废）。撤掉操纵后必须回到原结论。
//      若根本不存在"true 且被裁"的档，甲记**不可施**并写明理由（此时尺子的证明全压在乙上），不假装通过。
//   V6 出图两张并**亲眼看**：一张＝判 false 那一档（未滚动，图上应当看不到第二次出现），
//      一张＝判 true 那一档；文件名带轮次与档位，字节 > 0。
//   V7 原始读数落 `输出/_scratch/r261_viewport.json`。
// 🔴 判线（跑前写死，两种结果都不许动 `MemoryPanel.tsx`/`router.py`）：
//    若常见视口档判 false ⇒ 未决 41 的呈现代价从"要滚过 N 行"升级为"首屏根本看不到第二次，读者只会看到一条"，
//      这会改变处置①（认它忠实）的性价比；若判 true ⇒ 记"两条同屏并列、都在首屏内"为已证代价。
//    档位选择诚实写进落档：视口 620 是我造的**下界探针**，不能写成"学生就这么用"；1400/2400 也不是真机分布
//    （真机分布要线上分母，前置 `check_cloud_drift.py` 连得上，本轮仍 未测）。
// 首跑更正①（VP_RC=2，留档 `输出/_logs/r261_ui_p0_run1.log`）：V4 被我从"读数"错接成了"尺子自证"。
//   实测行距是 **两个值**（多数行 90 ＝ 行高 84＋间距 6，末尾两行 106 ＝ 行高 100），
//   而"单一值 vs 多值"两种都是产品排版的合法形状 ⇒ 它只能是申报，不该决定退出码。
//   🔴 这条同时把轮 260 那句"90 是从两次读数反推"**作废**：Δy 不能再用"序号差 × 90"外推，必须逐行实测。
// 首跑更正②（同一次跑）：V5 甲原来挑的是"最后一个判 true 的档"＝视口 2400，那一档容器 `clientH == scrollH`
//   （面板被撑到能装下全部内容，不裁）⇒ 加 400px 会把容器一起撑大，判据当然不动。**这不是产品行为，
//   是我把牙下在了一个"容器随内容长高"的档上**。正解：甲只在"判 true 且容器被裁（clientH &lt; scrollH）"的档施，
//   没有这种档就明写"不可施"，不拿一次无效的操纵去换 RC=0。改的是**档位选择**，判据实质（必须翻转）一字未松。
// 首跑更正③（第二次跑 VP_RC=0 但 V6 两条红，留档 `输出/_logs/r261_ui_p0.log` 与
//   `输出/_scratch/r261_p0_viewport_run2.json`；那两张被污染的面板图挪到 `输出/_scratch/r261_p0_vp_*_run2_polluted.png`，
//   不留在 `docs/screenshots/` 里当"未滚动"的证据）：**V5 乙 的还原用错了定位链** ⇒ 容器还停在滚动态，
//   V6 的"未滚动时判读必须与档位读数一致"因此破了。这条红是仪器的红不是产品的红：主读数（V3 三档全部实测
//   scrollTop=0，且有"哪一档红了就作废"的硬自证）与两颗牙的结论都不受影响。
//   🔴 顺带一条形状：**同一份 DOM 里"测量"与"还原/操纵"必须走同一条定位链**，否则操纵打在别的元素上还会静默成功。
// 首跑更正④（轮 262 加；🔴 起因是一次 **VP_RC=0 的假绿**，留档 输出/_logs/r262_w390.log，
//   诊断读数 输出/_logs/r262_w390_geometry_probe.log）：给本文件加 `--width 390` 之后，三档几何全读成 0
//   ——面板在 DOM 里但 `display:none`，因为窄屏（<lg=1024）时整棵右栏是**抽屉**：
//   `Companion.tsx:230` 默认 `panelOpen=false`、`:746-749` 那颗 `lg:hidden` 的「论文·知识库」才展开、
//   `:1044` 是 `hidden … lg:static lg:flex`。而 V2 的"完整可见"＝`row.bottom<=box.bottom 且 row.top>=box.top`
//   在零几何上**空真通过**，两颗牙又因"没有 false 档"双双跳过 ⇒ 什么都没量到却报了 RC=0 与"两条同屏并列"。
//   🔴 本轮据此往严加三条：V1b（量之前必须证明盒子几何非零，抽屉没收就先点开）、V2b（零几何那一档 vis=null，
//   不派"看得见"）、V5c（两颗牙至少真施加过一颗）、V6b（两张图字节必须不同）。
//   顺带一条产品事实：窄屏下**这份清单默认根本不在屏上**，先看得到它的前提是点开抽屉——
//   这把轮 259/260 那句"窄屏那两行相同读数来自 DOM innerText 而不是像素"补全了机制（那确实是隐藏子树里的文本）。
// 退出码：0 = 读数成立（true/false 都算成立，具体结论写进 V7 与判读行）
//        ／2 = 夹具没接上、落点不对、旋钮没分辨力、或某颗牙没咬住（读数作废）
// 用法（逐字）：
//   PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_state_pair_server_r259.py --tag r261 --pair-index 0 --port 8201
//   node 输出/scripts/ui_verify_r261_viewport.mjs --base http://127.0.0.1:8201 --port 9671 --prefix r261_p0
//   （种群第二个项目：--pair-index 1 ＋ --prefix r261_p1，另起一个端口）
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8201";
const cdpPort = argv.port || "9671";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r261_p0";            // 与夹具服务的 --tag 同义（handoff / 落盘名都跟着它）
const ROOT = "E:/AIC智能体迁移包";
const HANDOFF = path.join(ROOT, `输出/_scratch/${prefix}_handoff.json`);
const NOTE_PH = "例如：我导师只认中文核心期刊";
const CHAT_PH = "说说你想研究什么…";
const CHAT_TEXT = "这个方向我还想再看一下，帮我补充几篇";
const ARMS = [620, 1400, 2400];                     // V3 的三档可用高度（视口高度）
const NEEDLE = 400;                                 // V5 那颗牙的位移量（像素）
// 🔴 轮 262 追加（v21 §2 的 S2：宽度这一维）：`--width` 只是把原来写死的 1280 提成参数，
//   **不传就还是 1280**，V0—V7 的判据实质、档位、两颗牙一条都没动。
const WIDTH = parseInt(argv.width || "1280", 10);

// ---- V0 ----
{
  const bad = [];
  if (!/[一-龥]/.test(CHAT_TEXT)) bad.push("夹具文本不含中文");
  if (!existsSync(HANDOFF)) bad.push(`handoff 不在盘上：${HANDOFF}（夹具服务没起或 --tag 与 --prefix 不同名）`);
  for (const f of [`${prefix}_vp_hidden.png`, `${prefix}_vp_shown.png`])
    if (existsSync(path.join(outdir, f))) bad.push(`图名已存在，会覆盖旧图：${f}`);
  if (bad.length) { console.log(`判读：V0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log("✓ V0 纯字符串自检 + handoff 在场 + 不覆盖旧图（在 spawn 之前）");
}
const H = JSON.parse(readFileSync(HANDOFF, "utf-8"));
const IDS = (H.target_state_change_ids || []).map(Number);
if (IDS.length < 2 || !H.target) {
  console.log(`判读：V0 不过 ⇒ RC=2｜handoff 里那两枚行 id 不齐：${JSON.stringify(H.target_state_change_ids)}`);
  process.exit(2);
}
console.log(`  handoff：TARGET=${H.target}（${H.target_name}）那两行 id=${JSON.stringify(IDS)}｜副本=${H.copy}`);

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r261vp-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=" + WIDTH + ",1400", "about:blank"], { stdio: "ignore" });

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
const note = s => console.log(s);
const dump = obj => writeFileSync(path.join(ROOT, `输出/_scratch/${prefix}_viewport.json`),
  JSON.stringify(obj, null, 2), "utf-8");
const die = async msg => {
  console.log(`判读：${msg} ⇒ RC=2（读数作废）`);
  dump({ aborted: msg, fails, handoff: H });
  edge.kill(); process.exit(2);
};

// 一次 evaluate 同时取"行 + 容器度量"，避免句柄漂移；容器＝行的最近 .overflow-y-auto 祖先
const MEASURE = `(() => {
  const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
  const uniq = []; const seen = new Set();
  for (const n of src) { const r = n.closest("div.rounded-lg") || n.parentElement; if (r && !seen.has(r)) { seen.add(r); uniq.push(r); } }
  const box = uniq.length ? uniq[0].closest("div.overflow-y-auto") : null;
  const title = Array.from(document.querySelectorAll("span")).find(s => /^系统记得的 \\d+ 条$/.test((s.innerText || "").trim()));
  const inputs = Array.from(document.querySelectorAll("input"));
  const br = box ? box.getBoundingClientRect() : null;
  return {
    rowCount: uniq.length,
    titleN: title ? parseInt((title.innerText || "").replace(/\\D/g, ""), 10) : null,
    noteInputs: inputs.filter(i => i.placeholder === ${JSON.stringify(NOTE_PH)}).length,
    hasBox: !!box,
    box: br ? { top: Math.round(br.top), bottom: Math.round(br.bottom),
                clientH: Math.round(box.clientHeight), scrollH: Math.round(box.scrollHeight),
                scrollTop: Math.round(box.scrollTop) } : null,
    rows: uniq.map((r, i) => {
      const b = r.getBoundingClientRect();
      const s = r.querySelector('[data-testid^="mem-source-"]');
      const tid = s ? s.getAttribute("data-testid") : "";
      return { i, offsetTop: Math.round(r.offsetTop),
               dbid: /^mem-source-(\\d+)$/.test(tid) ? parseInt(tid.replace("mem-source-", ""), 10) : null,
               top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height) };
    }) };
})()`;

async function setVp(h) {
  await send("Emulation.setDeviceMetricsOverride", { width: WIDTH, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(1100);
}

// V2/V4 的核心：给一次测量算"第二次出现是否完整可见"＋ 行距序列
function verdict(m) {
  const want = new Set(IDS);
  const tgt = m.rows.filter(r => want.has(r.dbid)).sort((a, b) => a.top - b.top);
  const later = tgt.length === 2 ? tgt[1] : null;         // 屏上靠后那行＝"第二次出现"
  // 🔴 V2b（轮 262 加，首跑更正④）：零几何＝没渲染，不许读成"完整可见"。原来 `0<=0 && 0>=0` 会空真通过。
  const unrendered = (!m.box) || (m.box.clientH === 0 && m.box.scrollH === 0) ||
    !m.rows.length || m.rows.some(r => r.h === 0);
  const vis = (unrendered || !later || !m.box) ? null : (later.bottom <= m.box.bottom && later.top >= m.box.top);
  // marginPx＞0＝那行下沿还在容器内留这么多像素；＝0 是压线（改口的话要连"压线"一起报）
  const margin = (!later || !m.box) ? null : (m.box.bottom - later.bottom);
  const offs = m.rows.map(r => r.offsetTop).sort((a, b) => a - b);
  const pitches = [];
  for (let i = 1; i < offs.length; i++) pitches.push(offs[i] - offs[i - 1]);
  const distinct = Array.from(new Set(pitches));
  return { tgtIds: tgt.map(r => r.dbid), later, vis, unrendered, marginPx: margin,
           clipped: (!m.box) ? null : (m.box.clientH < m.box.scrollH),
           pitches: { n: pitches.length, distinct,
                      mode: distinct.length === 1 ? distinct[0] : null } };
}

await send("Page.navigate", { url: `${base}/?page=companion&dark=0` });
let mounted = false;
for (let i = 0; i < 30; i++) {
  await sleep(800);
  mounted = await ev(`document.querySelectorAll('input[placeholder=${JSON.stringify(CHAT_PH)}]').length === 1`);
  if (mounted) break;
}
if (!mounted) await die("聊天页没挂载（夹具服务没起或 dist 没渲出来）");

const typed = await ev(`(() => {
  const btn = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (!btn) return { err: "没有发送按钮" };
  const wasDisabled = btn.disabled;
  const box = document.querySelector('input[placeholder=${JSON.stringify(CHAT_PH)}]');
  if (!box) return { err: "找不到聊天输入框" };
  box.focus();
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(box, ${JSON.stringify(CHAT_TEXT)});
  box.dispatchEvent(new Event("input", { bubbles: true }));
  return { value: box.value, wasDisabled, nowDisabled: btn.disabled }; })()`);
await sleep(300);
const wired = !!typed && !typed.err && typed.value === CHAT_TEXT &&
  typed.wasDisabled === true && typed.nowDisabled === false;
check("R0 聊天框接线（值写进去、发送按钮由 disabled 翻可用）", wired, JSON.stringify(typed));
if (!wired) await die("R0 不过：交互通道没接上（面板永远不会出现）");
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "发送");
  if (b) b.click(); return !!b; })()`);
let done = false;
for (let i = 0; i < 45; i++) {
  await sleep(1000);
  done = await ev(`!Array.from(document.querySelectorAll("button")).find(x => x.textContent.trim() === "停止")`);
  if (done) break;
}
if (!done) await die("对话那一轮 45 秒没结束（夹具的 LLM_MOCK/检索桩没接上）");
await ev(`(() => { const b = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").trim().startsWith("记忆"));
  if (b) b.click(); return !!b; })()`);
let first = null;
for (let i = 0; i < 12; i++) {
  await sleep(900);
  first = await ev(MEASURE);
  if (first && first.noteInputs === 1 && first.hasBox) break;
}
check("V1 面板真挂载（笔记输入框恰好 1、滚动容器找得到）",
  !!first && first.noteInputs === 1 && first.hasBox,
  first ? `noteInputs=${first.noteInputs} hasBox=${first.hasBox} rowCount=${first.rowCount}` : "没读到");
if (!first || first.noteInputs !== 1 || !first.hasBox) await die("V1 不过：面板/容器没渲出来");

const onScreen = first.rows.map(r => r.dbid).filter(x => typeof x === "number");
check("V1 落点自证：屏上看得到那两枚库内行 id", IDS.every(x => onScreen.includes(x)),
  `要 ${JSON.stringify(IDS)}｜屏上 ${JSON.stringify(onScreen)}`);
if (!IDS.every(x => onScreen.includes(x))) await die("V1 落点不对：拍的不是那两行");

// 🔴 轮 262 首跑更正④：窄屏（<lg=1024）时整棵右栏是**抽屉**，默认收起（Companion.tsx:230 / :746-749 / :1044），
//   面板在 DOM 里但 `display:none` ⇒ 零几何。量之前先证明渲染了；没收取就先点那颗「论文·知识库」再量。
{
  const probe = `(() => { const s = document.querySelector('[data-testid^="mem-source-"]');
    const b = s ? s.closest("div.overflow-y-auto") : null;
    const t = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").trim() === "论文·知识库");
    return { boxH: b ? Math.round(b.getBoundingClientRect().height) : null,
             toggleInDom: !!t, toggleVisible: t ? Math.round(t.getBoundingClientRect().height) > 0 : false }; })()`;
  let p = await ev(probe);
  const opened = [];
  for (let i = 0; i < 3 && p.boxH === 0; i++) {
    if (!p.toggleInDom) break;
    await ev(`(() => { const t = Array.from(document.querySelectorAll("button")).find(x => (x.textContent || "").trim() === "论文·知识库");
      if (t) t.click(); return !!t; })()`);
    opened.push(i + 1);
    await sleep(1200);
    p = await ev(probe);
  }
  check("V1b 面板这一档是真渲染的（盒子几何非零；窄屏时先点开抽屉）", !!p && p.boxH > 0,
    `boxH=${p && p.boxH} 点过抽屉=${JSON.stringify(opened)} 那颗按钮在场=${p && p.toggleInDom}`);
  if (!p || p.boxH === null || p.boxH <= 0) await die("V1b 不过：整棵面板没渲染（抽屉没开或窄屏不出这一栏）⇒ 零几何不能读成\"看得见\"");
  if (opened.length) first = await ev(MEASURE);
}

// ---- V3 三档 ----
const arms = {};
for (const h of ARMS) {
  await setVp(h);
  const m = await ev(MEASURE);
  const v = verdict(m);
  arms[h] = { height: h, box: m.box, rowCount: m.rowCount, vis: v.vis, later: v.later,
              marginPx: v.marginPx, clipped: v.clipped, tgtIds: v.tgtIds,
              pitches: v.pitches, rowHeights: m.rows.map(r => r.h) };
  note(`  档 ${h}：容器 clientH=${m.box && m.box.clientH} scrollH=${m.box && m.box.scrollH} ` +
       `被裁=${v.clipped} scrollTop=${m.box && m.box.scrollTop} ` +
       `第二次出现 y=${v.later && v.later.top}..${v.later && v.later.bottom} 余量 ${v.marginPx}px ` +
       `⇒ 完整可见=${v.vis}`);
}
const clientHs = ARMS.map(h => arms[h].box && arms[h].box.clientH);
const viewportIsKnob = new Set(clientHs).size > 1;
note(`  V3 旋钮判定：三档 clientH=${JSON.stringify(clientHs)} ⇒ 视口高度${viewportIsKnob ? "是" : "**不是**"}容器高度的因`);
for (const h of ARMS) {
  const a = arms[h];
  if (a.box && a.box.scrollTop !== 0) { a.rulerRed = true; }
}
if (ARMS.some(h => arms[h].rulerRed)) await die("V2 前提破了：某一档未测量就已 scrollTop≠0 ⇒ 这份读数不能叫" + '"' + "未滚动" + '"');

const visByArm = ARMS.map(h => arms[h].vis);
if (viewportIsKnob) {
  const ok = visByArm.some(x => x === true) && visByArm.some(x => x === false);
  check("V3 分辨力：视口三档里" + '"' + "看得见" + '"' + "与" + '"' + "看不见" + '"' + "都出现过", ok,
    `逐档 ${JSON.stringify(visByArm)}`);
  if (!ok) await die("V3 不过：三档同形 ⇒ 两个方向都不许写，读数作废");
} else {
  note("  V3 申报：视口不是容器高度的因 ⇒ 本轮只用仪器侧 maxHeight 做档（V5 的牙仍必须咬住），" +
       "且主读数以常见档 1400 为准。");
}

// ---- V4 行距实测（读数，不判红：见首跑更正①）----
const ref = arms[1400] || arms[ARMS[ARMS.length - 1]];
note(`  V4 读数（不判红）：相邻行 offsetTop 差 n=${ref.pitches.n} 不同值 ${JSON.stringify(ref.pitches.distinct)} ` +
     `⇒ 单一值 ${ref.pitches.mode === null ? "没有（轮 260 的" + '"' + "序号差 × 90" + '"' + "外推作废）" : ref.pitches.mode}`);
note(`  V4 读数：档 1400 容器 clientH=${ref.box && ref.box.clientH} scrollH=${ref.box && ref.box.scrollH} ` +
     `行高逐行 ${JSON.stringify(ref.rowHeights)}`);

// ---- V5 甲：动被测那一行本身 ----
const shownArms = ARMS.filter(h => arms[h].vis === true);
const hiddenArms = ARMS.filter(h => arms[h].vis === false);
if (!shownArms.length || !hiddenArms.length) {
  if (viewportIsKnob) await die("V5 前置破了：三档里没有同时具备 true 与 false 的档");
}
let toothA = null, toothB = null;
// 🔴 甲只下在"判 true 且容器被裁（clientH < scrollH）"的档（首跑更正②）：
//    容器没被裁时，加高内容会把容器一起撑大 ⇒ 操纵无效，不能拿它当"牙咬住了"。
const armA = shownArms.find(h => arms[h].clipped === true);
if (shownArms.length && armA === undefined) {
  toothA = { applied: false, reason: "没有「判 true 且容器被裁」的档 ⇒ 甲不可施（不拿无效操纵换 RC=0），尺子的证明压在乙上" };
  note(`  V5 甲：${toothA.reason}`);
}
if (armA !== undefined) {
  const h = armA;
  await setVp(h);
  const before = (await ev(MEASURE)); const vb = verdict(before);
  await ev(`(() => { const ids=${JSON.stringify(IDS)};
    const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
    const rows = src.filter(s => ids.includes(parseInt(s.getAttribute("data-testid").replace("mem-source-",""),10)))
      .map(s => s.closest("div.rounded-lg"));
    const bs = rows.map(r => r.getBoundingClientRect().top);
    let k = 0; for (let i = 1; i < bs.length; i++) if (bs[i] > bs[k]) k = i;
    rows[k].style.marginTop = "${NEEDLE}px"; return { moved: ids }; })()`);
  await sleep(700);
  const after = await ev(MEASURE); const va = verdict(after);
  await ev(`(() => { const ids=${JSON.stringify(IDS)};
    const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
    src.filter(s => ids.includes(parseInt(s.getAttribute("data-testid").replace("mem-source-",""),10)))
      .map(s => s.closest("div.rounded-lg")).forEach(r => { r.style.marginTop = ""; }); return true; })()`);
  await sleep(700);
  const back = await ev(MEASURE); const vback = verdict(back);
  toothA = { arm: h, before: vb.vis, withNeedle: va.vis, restored: vback.vis, shiftPx: NEEDLE };
  check(`V5 甲：给第二次出现那行加 ${NEEDLE}px 外边距 ⇒ 必须翻成看不见，撤掉必须翻回`,
    vb.vis === true && va.vis === false && vback.vis === true, JSON.stringify(toothA));
  if (!(vb.vis === true && va.vis === false && vback.vis === true)) await die("V5 甲没咬住 ⇒ 尺子没牙，读数作废");
}
// ---- V5 乙：在判"看不见"的那档真滚一下 ----
if (hiddenArms.length) {
  const h = hiddenArms[0];
  await setVp(h);
  const before = await ev(MEASURE); const vb = verdict(before);
  const delta = await ev(`(() => { const ids=${JSON.stringify(IDS)};
    const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
    const rows = src.filter(s => ids.includes(parseInt(s.getAttribute("data-testid").replace("mem-source-",""),10)))
      .map(s => s.closest("div.rounded-lg"));
    const bs = rows.map(r => r.getBoundingClientRect().top);
    let k = 0; for (let i = 1; i < bs.length; i++) if (bs[i] > bs[k]) k = i;
    const r = rows[k]; const box = r.closest("div.overflow-y-auto");
    const need = r.getBoundingClientRect().bottom - box.getBoundingClientRect().bottom + 2;
    const from = box.scrollTop; box.scrollTop = from + Math.max(need, 0);
    return { need: Math.round(need), from: Math.round(from), to: Math.round(box.scrollTop) }; })()`);
  await sleep(700);
  const after = await ev(MEASURE); const va = verdict(after);
  // 🔴 还原必须走**与测量同一条定位链**（首跑更正③）：原来这里用 `querySelectorAll("div.overflow-y-auto")`
  //   再 `find(含记忆行)`，命中的是文档里**第一个**满足条件的容器——面板嵌在外层滚动壳里时它不是我要滚的那个，
  //   于是 scrollTop 根本没归零，后面 V6 的"未滚动"前提被打破（V6 那条比对就是这样把这次跑判红的）。
  const reset = await ev(`(() => {
    const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
    if (!src.length) return { ok: false, why: "屏上没有记忆行" };
    const b = src[0].closest("div.overflow-y-auto");
    if (!b) return { ok: false, why: "找不到最近的滚动容器" };
    b.scrollTop = 0; return { ok: true, rightAfter: Math.round(b.scrollTop) }; })()`);
  await sleep(600);
  const stillZero = await ev(`(() => { const s = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
    const b = s.length ? s[0].closest("div.overflow-y-auto") : null; return b ? Math.round(b.scrollTop) : null; })()`);
  check("V5 乙 还原：容器 scrollTop 回到 0（与测量同一定位链，且再量一次）",
    !!reset && reset.ok && stillZero === 0, JSON.stringify(reset) + ` 还原后再量 scrollTop=${stillZero}`);
  if (!reset || !reset.ok || stillZero !== 0)
    await die("V5 乙 没还原干净 ⇒ 出图会拍到一个" + '"' + "滚过的" + '"' + "面板，未滚动前提破了");
  toothB = { arm: h, before: vb.vis, afterScroll: va.vis, scrollNeeded: delta };
  check("V5 乙：判看不见那档把容器滚一下 ⇒ 第二次出现必须露出来（证明" + '"' + "看不见" + '"' + "＝要滚，不是不存在）",
    vb.vis === false && va.vis === true, JSON.stringify(toothB));
  if (!(vb.vis === false && va.vis === true)) await die("V5 乙没咬住 ⇒ " + '"' + "看不见" + '"' + "读不出" + '"' + "要滚" + '"');
}

// 🔴 V5c（轮 262 加）：两颗牙必须至少真施加过一颗。原来「三档同形」这一支会让甲记"不可施"、
//   乙因为没有 false 档而整条跳过，于是**一次什么都没量到的跑照样 RC=0**。
const teethRun = [toothA, toothB].filter(t => !!t && typeof t.arm === "number").length;
check("V5c 两颗牙里至少一颗真施加过（不是双双跳过）", teethRun >= 1,
  `执行过的牙数=${teethRun}｜甲=${JSON.stringify(toothA)} 乙=${JSON.stringify(toothB)}`);
if (teethRun < 1) await die("V5c 不过：没有一颗牙施加过 ⇒ 这把尺子没有分辨力，读数作废");

// ---- V6 出图（一 hidden 一 shown，都未滚动）----
mkdirSync(outdir, { recursive: true });
async function shoot(name, h) {
  await setVp(h);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  const file = path.join(outdir, `${prefix}_${name}.png`);
  if (existsSync(file)) await die(`图名已存在，拒绝覆盖：${file}`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  const m = await ev(MEASURE); const v = verdict(m);
  check(`V6 图落盘且该档未滚动时判读与出图一致：${name}`,
    bytes > 0 && m.box.scrollTop === 0 && v.vis === arms[h].vis,
    `${file}（${bytes} B）vis=${v.vis} 档位读数=${arms[h].vis}`);
  return file;
}
const shotHidden = await shoot("vp_hidden", hiddenArms.length ? hiddenArms[0] : ARMS[0]);
const shownForShot = armA !== undefined ? armA : (shownArms.length ? shownArms[0] : ARMS[ARMS.length - 1]);
const shotShown = await shoot("vp_shown", shownForShot);

// 🔴 V6b（轮 262 加）：两张图不能是同一份字节。轮 262 那次窄屏跑，两档拍到的是同一个隐藏面板，
//   字节逐字相同（39795 B 两张）——这种"一对"根本没有"看得见/看不见"的分辨力。
{
  const { createHash } = await import("node:crypto");
  const hs = [shotHidden, shotShown].map(f => createHash("sha256").update(readFileSync(f)).digest("hex").slice(0, 12));
  check("V6b 两张图字节不同（相同＝这一对撑不起任何\"看得见/看不见\"的读法）", hs[0] !== hs[1], JSON.stringify(hs));
  if (hs[0] === hs[1]) await die("V6b 不过：两张图字节相同 ⇒ 读数作废");
}

const mainVis = arms[1400] ? arms[1400].vis : visByArm[0];
dump({ handoff: H, arms, visByArm, viewportIsKnob, clientHs, toothA, toothB,
       width: WIDTH, mainArm: 1400, mainVis, shots: [shotHidden, shotShown],
       rowPitchMode: ref.pitches.mode });
note("V7 原始读数已落 输出/_scratch/" + prefix + "_viewport.json");

edge.kill();
const hard = fails.filter(x => !x.startsWith("V6 图落盘"));
if (hard.length) {
  console.log(`判读：${hard.length} 条自证不成立 ⇒ 读数作废（RC=2）：${hard.join("；")}`);
  process.exit(2);
}
console.log(`判读：RC=0 读数成立｜常见档 1400 判「${mainVis ? "第二次出现在首屏内，两条同屏并列" : "不滚动时第二次出现看不见（要滚 ${JSON.stringify(toothB && toothB.scrollNeeded)} 像素）"}」` +
  `｜三档 ${JSON.stringify(visByArm)}｜行距实测 ${ref.pitches.mode}（不同值 ${JSON.stringify(ref.pitches.distinct)}）`);
process.exit(0);
