// 轮 262 呈现面 S1：记忆清单那个盒子的高度**到底由谁定**（把轮 261 只申报过的"视口是因"落到机制上）。
//
// 出处＝v21 接棒件 §2 预登记的轮 262 Step 1（S1 那一腿）。
// 假设（跑之前写死在这里，来自现读源码，不来自任何文档抄本）：
//   `code/yanban/webui/src/pages/MemoryPanel.tsx:154` 在 **未命中跳转** 那一支给清单盒子打
//   `max-h-[46vh]`＋`overflow-y-auto` ⇒ 于是
//     A1 浏览器算出的 `getComputedStyle(box).maxHeight` 必须 ≡ 0.46 × 视口高（逐字＝Tailwind 任意值 46vh）；
//     A2 盒子 `clientHeight` 必须 = min(那个 px, 内容 `scrollHeight`)（＝帽子只在封顶以下 binding）。
//   若 A1/A2 任一不过 ⇒ 我把高度归因错了（可能是父级 flex 或别处 CSS），RC=2，本轮那条结论不写。
// 夹具服务＝`输出/scripts/ui_state_pair_server_r259.py --tag <prefix> --pair-index N --port ...`
//   （只桩 `prepare_context` 的 pid 一处；副本库；LLM_MOCK ⇒ **零真检索、零真模型调用、零产品代码改动**）。
//
// 预登记判据（红了只能改**测量**并把理由追加在这里，判据实质不许放宽）
//   P0 不碰浏览器的自检跑在 spawn(EDGE) 之前（轮 246 实测：之后 exit(2) 会撞 Windows libuv 断言变 127）。
//      图名必须不存在（不覆盖旧图）。
//   P1 面板真挂载（笔记输入框恰好 1、滚动容器找得到）＋ 落点自证：屏上 `mem-source-<id>` 的行 id 集合
//      必须含 handoff 里那两枚库内行 id（不含 ⇒ 我量的不是那两行，RC=2）。
//   P2 🔴 **认盒**：打印盒子的 `className` 全文、`getComputedStyle` 的 `maxHeight/overflowY/display`、
//      以及父链三层的 `display/height/overflow`。父链只**申报**不作判据（轮 261 首跑更正①的教训：
//      合法形状不该决定退出码）。
//   P3 🔴 **A1＋A2 逐档检验**：五档视口高（500/733/900/1117/3000，🔴 刻意避开轮 261 用过的 620/1400/2400，
//      免得用同一批数自证）。每档要求
//        |computedMaxPx − 0.46·H| ≤ 1.5 且 |clientH − min(computedMaxPx, scrollH)| ≤ 1.5。
//      任一档不过 ⇒ RC=2（归因错）。申报项：`computedMaxPx / H` 的比值序列（🔴 这条区分「vh」与「固定 px」：
//      固定 px 的比值会随档漂）与「封顶视口高 = scrollH / 0.46」（高于它帽子就不再 binding）。
//   P4 🔴 **牙甲（必须动）**：只在"帽子 binding"的档（|clientH − 0.46·H| ≤ 1.5）把 `box.style.maxHeight="none"`
//      ⇒ `clientH` 必须变成 `scrollH`（不再被裁）；还原（清掉行内样式）后必须回到 0.46·H。
//      没有 binding 档 ⇒ 记**不可施**并写理由，不拿一次无效操纵换 RC=0（轮 261 首跑更正②）。
//   P5 🔴 **牙乙（正向对照，必须静默）**：把 `box.style.maxHeight` 写成**浏览器自己报出的那串 px**（逐字等价改写）
//      ⇒ `clientH` 必须**不变**。这条挡的是"我把 vh 读成了别的量、操纵当然不动但我误读成'帽子不起作用'"；
//      乙动了 ⇒ 尺子没牙，RC=2。
//   P6 🔴 测量、操纵、还原三者共用同一条定位链（轮 261 首跑更正③）：还原后再量一次 `scrollTop` 必须为 0。
//   P7 出图两张并**亲眼看**：一档帽子 binding（清单被裁）、一档高于封顶（帽子不再起作用、盒子=内容高），
//      文件名带轮次与档位，字节 > 0，且出图时 `scrollTop=0`。
//   P8 原始读数落 `输出/_scratch/<prefix>_cause.json`。
// 🔴 判线（跑前写死，两种结果都不许动 `MemoryPanel.tsx`）：
//    A1+A2 成立 ⇒ 未决 41 那句"面板没有'一屏几条'的产品常量"要收窄：**有一个容器高度常量 46vh**，
//      "一屏几条"是它的派生量（还要行高，而行高逐行不同＝轮 261 已量 [90,106]）；
//    不成立 ⇒ 我此前所有"视口档位"读数都失去机制支点，只能记成"未定性"，并把归因登记成新未决。
// 天花板（跑前就写，不许事后补）：① 五档都是**我造的视口**，不是真机分布（线上分母自轮 248 起未测）；
//   ② `46vh` 只在"未命中跳转"那一支 ⇒ 命中那一支（`MemoryPanel.tsx:154` 三元左边，`:50` 会 scrollIntoView）
//      本轮**没上屏量**，它需要"看这一条"那颗按钮真被点过（轮 205/206 在线上做过，本地夹具这轮没做）；
//   ③ `deviceScaleFactor=1`、`--hide-scrollbars`，滚动条占位没算进 `clientHeight`。
// 退出码：0 = A1+A2 成立且两颗牙各自咬住/静默（读数具体形状写进 P8 与判读行）
//        ／2 = 夹具没接上、落点不对、归因不成立、或牙没咬住（读数作废）
// 用法（逐字）：
//   PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_state_pair_server_r259.py --tag r262_cause --pair-index 0 --port 8211
//   node 输出/scripts/ui_verify_r262_container_cause.mjs --base http://127.0.0.1:8211 --port 9681 --prefix r262_cause
import { mkdirSync, writeFileSync, mkdtempSync, statSync, existsSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[++i];
}
const base = argv.base || "http://127.0.0.1:8211";
const cdpPort = argv.port || "9681";
const outdir = argv.outdir || "code/yanban/docs/screenshots";
const prefix = argv.prefix || "r262_cause";
const ROOT = "E:/AIC智能体迁移包";
const HANDOFF = path.join(ROOT, `输出/_scratch/${prefix}_handoff.json`);
const NOTE_PH = "例如：我导师只认中文核心期刊";
const CHAT_PH = "说说你想研究什么…";
const CHAT_TEXT = "这个方向我还想再看一下，帮我补充几篇";
const VH_FRAC = 0.46;                    // 出处＝MemoryPanel.tsx:154 的 `max-h-[46vh]`（本轮现读，非抄本）
const ARMS = [500, 733, 900, 1117, 3000];
const TOL = 1.5;                         // 像素容差（clientHeight 取整、vh 为浮点）

// ---- P0 ----
{
  const bad = [];
  if (!/[一-龥]/.test(CHAT_TEXT)) bad.push("夹具文本不含中文");
  if (!existsSync(HANDOFF)) bad.push(`handoff 不在盘上：${HANDOFF}（夹具服务没起或 --tag 与 --prefix 不同名）`);
  for (const f of [`${prefix}_cap_binding.png`, `${prefix}_cap_over.png`])
    if (existsSync(path.join(outdir, f))) bad.push(`图名已存在，会覆盖旧图：${f}`);
  if (bad.length) { console.log(`判读：P0 不过 ⇒ RC=2：${bad.join("；")}`); process.exit(2); }
  console.log("✓ P0 纯字符串自检 + handoff 在场 + 不覆盖旧图（在 spawn 之前）");
}
const H = JSON.parse(readFileSync(HANDOFF, "utf-8"));
const IDS = (H.target_state_change_ids || []).map(Number);
if (IDS.length < 2 || !H.target) {
  console.log(`判读：P0 不过 ⇒ RC=2｜handoff 里那两枚行 id 不齐：${JSON.stringify(H.target_state_change_ids)}`);
  process.exit(2);
}
console.log(`  handoff：TARGET=${H.target}（${H.target_name}）那两行 id=${JSON.stringify(IDS)}｜副本=${H.copy}`);

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const { spawn } = await import("node:child_process");
const profile = mkdtempSync(path.join(tmpdir(), "r262cc-"));
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--window-size=1280,1400", "about:blank"], { stdio: "ignore" });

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
const dump = obj => writeFileSync(path.join(ROOT, `输出/_scratch/${prefix}_cause.json`),
  JSON.stringify(obj, null, 2), "utf-8");
const die = async msg => {
  console.log(`判读：${msg} ⇒ RC=2（读数作废）`);
  dump({ aborted: msg, fails, handoff: H });
  edge.kill(); process.exit(2);
};

// 🔴 同一条定位链：盒子＝记忆行的最近 .overflow-y-auto 祖先（与轮 261 一致，P6 的还原也走它）
const MEASURE = `(() => {
  const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
  const uniq = []; const seen = new Set();
  for (const n of src) { const r = n.closest("div.rounded-lg") || n.parentElement; if (r && !seen.has(r)) { seen.add(r); uniq.push(r); } }
  const box = uniq.length ? uniq[0].closest("div.overflow-y-auto") : null;
  const inputs = Array.from(document.querySelectorAll("input"));
  const cs = box ? getComputedStyle(box) : null;
  const chain = [];
  let p = box ? box.parentElement : null;
  for (let i = 0; p && i < 3; i++, p = p.parentElement) {
    const s = getComputedStyle(p);
    chain.push({ d: s.display, h: s.height, ov: s.overflowY, cls: (p.className || "").toString().slice(0, 60) });
  }
  return {
    rowCount: uniq.length,
    noteInputs: inputs.filter(i => i.placeholder === ${JSON.stringify(NOTE_PH)}).length,
    hasBox: !!box,
    // 🔴 诊断三件（首跑 P1 红在 rowCount=0 之后加的）：面板标题那个 N、空态那句在不在、页面上所有按钮文本
    titleN: (() => { const s = Array.from(document.querySelectorAll("span"))
        .find(x => /^系统记得的 \\d+ 条$/.test((x.innerText || "").trim()));
      return s ? parseInt((s.innerText || "").replace(/\\D/g, ""), 10) : null; })(),
    emptyShown: !!Array.from(document.querySelectorAll("div")).find(d => (d.innerText || "").startsWith("还没有记忆")),
    buttonLabels: Array.from(document.querySelectorAll("button")).map(b => (b.innerText || "").trim()).filter(Boolean).slice(0, 24),
    box: box ? {
      cls: (box.className || "").toString(),
      clientH: Math.round(box.clientHeight), scrollH: Math.round(box.scrollHeight),
      scrollTop: Math.round(box.scrollTop), rectH: +box.getBoundingClientRect().height.toFixed(2),
      maxH: cs.maxHeight, ovY: cs.overflowY, disp: cs.display,
      inlineMaxH: box.style.maxHeight || ""
    } : null,
    parentChain: chain,
    rows: uniq.map((r, i) => {
      const b = r.getBoundingClientRect();
      const s = r.querySelector('[data-testid^="mem-source-"]');
      const tid = s ? s.getAttribute("data-testid") : "";
      return { i, offsetTop: Math.round(r.offsetTop),
               dbid: /^mem-source-(\\d+)$/.test(tid) ? parseInt(tid.replace("mem-source-", ""), 10) : null,
               top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height) };
    }) };
})()`;

const SETMAX = v => `(() => {
  const src = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
  if (!src.length) return false;
  const b = src[0].closest("div.overflow-y-auto");
  if (!b) return false;
  b.style.maxHeight = ${JSON.stringify(v)};
  return true; })()`;

async function setVp(h) {
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: h, deviceScaleFactor: 1, mobile: false });
  await sleep(1000);
}
// 🔴 首跑更正①（第三次跑才暴露，留档 输出/_logs/r262_cause_run2.log）：这里原来是 `[\\d.]`——
//   在**正则字面量**里 `\\` 是"一个反斜杠字符"而不是数字类，于是 "230px" 解析成 null，
//   五档 Δ 全打 `?`、A1/A2 全判不中 ⇒ RC=2。测量本身没错（230/337.18/414/513.82/1196 就在日志里），
//   红在仪器。改的是**解析**（单反斜杠），判据实质（±1.5px）一字未松。
const px = s => { const mm = /(-?[\d.]+)px/.exec(s || ""); return mm ? parseFloat(mm[1]) : null; };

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
check("P1 聊天框接线（值写进去、发送按钮由 disabled 翻可用）", wired, JSON.stringify(typed));
if (!wired) await die("P1 不过：交互通道没接上（面板永远不会出现）");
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
check("P1 面板真挂载（笔记输入框恰好 1、滚动容器找得到）",
  !!first && first.noteInputs === 1 && first.hasBox,
  first ? `noteInputs=${first.noteInputs} hasBox=${first.hasBox} rowCount=${first.rowCount} ` +
        `标题N=${first.titleN} 空态=${first.emptyShown}` : "没读到");
if (!first || first.noteInputs !== 1 || !first.hasBox) {
  if (first) note(`  诊断：按钮文本 ${JSON.stringify(first.buttonLabels)}`);
  await die("P1 不过：面板/容器没渲出来");
}

const onScreen = first.rows.map(r => r.dbid).filter(x => typeof x === "number");
check("P1 落点自证：屏上看得到那两枚库内行 id", IDS.every(x => onScreen.includes(x)),
  `要 ${JSON.stringify(IDS)}｜屏上 ${JSON.stringify(onScreen)}`);
if (!IDS.every(x => onScreen.includes(x))) await die("P1 落点不对：量的不是那两行");

// ---- P2 认盒（申报）----
note(`  P2 认盒：className="${first.box.cls}"`);
note(`  P2 认盒：computed maxHeight=${first.box.maxH} overflowY=${first.box.ovY} display=${first.box.disp} 行内样式="${first.box.inlineMaxH}"`);
note(`  P2 父链（只申报不判红）：${JSON.stringify(first.parentChain)}`);
check("P2 帽子在场（未命中跳转那一支：computed max-height 不是 none）",
  !!first.box.maxH && first.box.maxH !== "none", `maxHeight=${first.box.maxH}`);
if (!first.box.maxH || first.box.maxH === "none") await die("P2 不过：这一趟没打到 max-h-[46vh] 那一支，A1/A2 没有对象");

// ---- P3 逐档检验 A1/A2 ----
const arms = {};
for (const h of ARMS) {
  await setVp(h);
  const m = await ev(MEASURE);
  const maxPx = px(m.box && m.box.maxH);
  const pred = (maxPx === null || !m.box) ? null : Math.min(maxPx, m.box.scrollH);
  const dMax = (maxPx === null) ? null : Math.abs(maxPx - VH_FRAC * h);
  const dClient = (pred === null) ? null : Math.abs(m.box.clientH - pred);
  arms[h] = { height: h, maxH: m.box && m.box.maxH, maxPx, clientH: m.box && m.box.clientH,
              scrollH: m.box && m.box.scrollH, scrollTop: m.box && m.box.scrollTop,
              ratio: maxPx === null ? null : maxPx / h, pred, dMax, dClient,
              binding: pred !== null && Math.abs(m.box.clientH - maxPx) <= TOL && maxPx < m.box.scrollH };
  note(`  档 ${h}：computed max=${m.box && m.box.maxH}（0.46·H=${(VH_FRAC * h).toFixed(2)}，Δ${dMax === null ? "?" : dMax.toFixed(2)}）` +
       `｜clientH=${m.box && m.box.clientH} scrollH=${m.box && m.box.scrollH} 预测=${pred === null ? "?" : pred.toFixed(1)} Δ${dClient === null ? "?" : dClient.toFixed(1)}` +
       `⇒ A1=${dMax !== null && dMax <= TOL ? "中" : "不中"} A2=${dClient !== null && dClient <= TOL ? "中" : "不中"}`);
}
const a1ok = ARMS.every(h => arms[h].dMax !== null && arms[h].dMax <= TOL);
const a2ok = ARMS.every(h => arms[h].dClient !== null && arms[h].dClient <= TOL);
check("P3 A1：五档 computed max-height 都逐字等于 0.46×视口高（±1.5px）", a1ok,
  `逐档 Δ ${JSON.stringify(ARMS.map(h => arms[h].dMax === null ? null : +arms[h].dMax.toFixed(2)))}`);
check("P3 A2：五档 clientHeight 都等于 min(computed max, scrollHeight)（±1.5px）", a2ok,
  `逐档 Δ ${JSON.stringify(ARMS.map(h => arms[h].dClient === null ? null : +arms[h].dClient.toFixed(2)))}`);
if (!a1ok || !a2ok) await die("P3 不过：A1/A2 至少一档不成立 ⇒ 高度不是 46vh 定的，归因作废（本轮结论不写）");

const ratios = ARMS.map(h => +arms[h].ratio.toFixed(4));
const scrollHs = ARMS.map(h => arms[h].scrollH);
const capAboveH = Math.max(...scrollHs) / VH_FRAC;
note(`  P3 申报：比值序列 max/H = ${JSON.stringify(ratios)}（恒为 ${VH_FRAC} ⇒ 单位是 vh 而不是固定 px；固定 px 会随档漂）`);
note(`  P3 申报：各档 scrollH = ${JSON.stringify(scrollHs)}｜封顶视口高 = scrollH/${VH_FRAC} = ${capAboveH.toFixed(0)}px（高于它帽子不再 binding）`);

// ---- P4 牙甲：必须动 ----
const bindingArms = ARMS.filter(h => arms[h].binding);
let toothA = null, toothB = null;
if (!bindingArms.length) {
  toothA = { applied: false, reason: "没有帽子 binding 的档 ⇒ 甲不可施（不拿无效操纵换 RC=0）" };
  note(`  P4 甲：${toothA.reason}`);
} else {
  const h = bindingArms[0];
  await setVp(h);
  const before = await ev(MEASURE);
  await ev(SETMAX("none"));
  await sleep(800);
  const after = await ev(MEASURE);
  await ev(SETMAX(""));                       // 还原＝清掉行内样式，回到类里那一句（同一条定位链）
  await sleep(800);
  const back = await ev(MEASURE);
  const zero = await ev(`(() => { const s = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
    const b = s.length ? s[0].closest("div.overflow-y-auto") : null; return b ? Math.round(b.scrollTop) : null; })()`);
  toothA = { arm: h, before: { clientH: before.box.clientH, maxH: before.box.maxH },
             none: { clientH: after.box.clientH, maxH: after.box.maxH, scrollH: after.box.scrollH },
             restored: { clientH: back.box.clientH, maxH: back.box.maxH }, scrollTopAfterRestore: zero };
  const moved = after.box.clientH > before.box.clientH + TOL && Math.abs(after.box.clientH - after.box.scrollH) <= TOL;
  const restoredOk = Math.abs(back.box.clientH - VH_FRAC * h) <= TOL;
  check("P4 牙甲：maxHeight 改 none ⇒ clientH 必须长到 scrollH；还原必须回到 0.46·H",
    moved && restoredOk && zero === 0, JSON.stringify(toothA));
  if (!(moved && restoredOk && zero === 0)) await die("P4 牙甲没咬住 ⇒ 尺子没牙，读数作废");
}
// ---- P5 牙乙：等价改写必须静默 ----
if (bindingArms.length) {
  const h = bindingArms[0];
  await setVp(h);
  const before = await ev(MEASURE);
  const literal = before.box.maxH;                 // 浏览器自己报的那串 px，逐字写回去
  await ev(SETMAX(literal));
  await sleep(800);
  const after = await ev(MEASURE);
  await ev(SETMAX(""));
  await sleep(700);
  const back = await ev(MEASURE);
  toothB = { arm: h, literal, before: before.box.clientH, withLiteral: after.box.clientH, restored: back.box.clientH };
  const silent = Math.abs(after.box.clientH - before.box.clientH) <= TOL &&
    Math.abs(back.box.clientH - before.box.clientH) <= TOL;
  check("P5 牙乙：把 max-height 写成浏览器报出的同一串 px ⇒ clientH 必须不动（正向对照，动了就是尺子没牙）",
    silent, JSON.stringify(toothB));
  if (!silent) await die("P5 牙乙动了 ⇒ 等价改写不静默，P3 那两条 Δ 不能算证据");
}
const zeroFinal = await ev(`(() => { const s = Array.from(document.querySelectorAll('[data-testid^="mem-source-"]'));
  const b = s.length ? s[0].closest("div.overflow-y-auto") : null; return b ? { top: Math.round(b.scrollTop), cls: b.className } : null; })()`);
check("P6 还原干净：行内样式已空、容器 scrollTop=0（测量/操纵/还原同一条定位链）",
  !!zeroFinal && zeroFinal.top === 0 && /max-h-\[46vh\]/.test(zeroFinal.cls), JSON.stringify(zeroFinal));
if (!zeroFinal || zeroFinal.top !== 0 || !/max-h-\[46vh\]/.test(zeroFinal.cls)) await die("P6 不过：还原没回到原状，出图会拍到被操纵过的面板");

// ---- P7 出图 ----
mkdirSync(outdir, { recursive: true });
const shotBinding = bindingArms.length ? bindingArms[0] : ARMS[0];
const shotOver = ARMS.filter(h => !arms[h].binding).slice(-1)[0] || ARMS[ARMS.length - 1];
async function shoot(name, h) {
  await setVp(h);
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  const file = path.join(outdir, `${prefix}_${name}.png`);
  if (existsSync(file)) await die(`图名已存在，拒绝覆盖：${file}`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const bytes = statSync(file).size;
  const m = await ev(MEASURE);
  // 🔴 出图那一趟**独立重算一次** A2（不复用 P3 的表）：拿这一次实测的 max/scrollH 重新预测 clientH。
  //    （写成 `binding === clientH <= scrollH` 会退化成链式比较、恒真，抓不到任何东西。）
  const maxPx2 = px(m.box && m.box.maxH);
  const pred2 = (maxPx2 === null || !m.box) ? null : Math.min(maxPx2, m.box.scrollH);
  const a2Again = pred2 !== null && Math.abs(m.box.clientH - pred2) <= TOL;
  check(`P7 图落盘、出图时未滚动、且该档 A2 独立重算仍中：${name}`,
    bytes > 0 && m.box.scrollTop === 0 && a2Again,
    `${file}（${bytes} B）档 ${h} clientH=${m.box.clientH} scrollH=${m.box.scrollH} max=${m.box.maxH} 预测=${pred2}`);
  return file;
}
const shotA = await shoot("cap_binding", shotBinding);
const shotB = await shoot("cap_over", shotOver);

dump({ handoff: H, vhFraction: VH_FRAC, arms, a1ok, a2ok, ratios, scrollHs,
       capAboveViewportPx: +capAboveH.toFixed(1), toothA, toothB, shots: [shotA, shotB] });
note("P8 原始读数已落 输出/_scratch/" + prefix + "_cause.json");

edge.kill();
const hard = fails.filter(x => !x.startsWith("P7 图落盘"));
if (hard.length) {
  console.log(`判读：${hard.length} 条自证不成立 ⇒ 读数作废（RC=2）：${hard.join("；")}`);
  process.exit(2);
}
console.log(`判读：CAUSE_RC=0 归因成立｜清单盒子高度 = min(0.46×视口高, 内容 scrollH)，出处＝MemoryPanel.tsx:154 的 max-h-[46vh]` +
  `｜五档比值 ${JSON.stringify(ratios)}｜封顶视口高 ${capAboveH.toFixed(0)}px｜binding 档 ${JSON.stringify(bindingArms)}`);
process.exit(0);
