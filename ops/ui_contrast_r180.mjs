// 暗色/亮色主题的 WCAG 对比度实测（轮 180 起的仪器，零模型调用、只读渲染面）。
//
// 为什么欠着：轮 163—179 的目视通道有 23 条 CDP 判据，全都量"在不在、排得对不对、看不看得见"，
// **没有一条量"对比度够不够"**——文档里"暗色主题已落地"这句话从没配过 4.5:1 的数。
// WCAG 2.1 AA：正文 4.5:1，大字号（≥24px，或 ≥18.66px 且字重 ≥700）3.0:1。
//
// 用法：node 输出/scripts/ui_contrast_r180.mjs --base http://127.0.0.1:9388 --port 9438 --selfcheck
//      node 输出/scripts/ui_contrast_r180.mjs --base http://127.0.0.1:9388 --port 9438
// 判据（跑前写死）：
//   C0 `--selfcheck`：三组手算对（#000/#fff=21.00 过、#777/#fff=4.48 不过、#767676/#fff=4.54 过）
//      逐一对上且分类正确，否则 RC=1 拒绝出数（**先证明尺子会数，再拿它量产品**）。
//   C1 每一档（主题×视口）都要有 ≥MIN_TEXTS 个可见文本节点，否则该档 RC=2（页面没渲染出来，
//      不能读成"对比度都合格"）。
//   C2 合格率 = 通过数/总数；任一档有不合格 ⇒ 打印最差的 8 组（按 fg|bg|类名去重并带出现次数），RC=3。
//   C3 全部档都 0 不合格 ⇒ RC=0。
// 已知限制（不粉饰）：只按 `color` 与祖先链 `background-color` 合成，
//   不处理 `background-image`/渐变下的文字、不处理整屏 `opacity` 叠加、不判断元素是否被遮挡。
import { mkdirSync, existsSync } from "node:fs";

const argv = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith("--")) argv[a.slice(2)] = process.argv[i + 1] && !process.argv[i + 1].startsWith("--") ? process.argv[++i] : "1";
}
const base = argv.base || "http://127.0.0.1:9388";
const cdpPort = argv.port || "9438";
const minTexts = Number(argv.min || 40);

const EDGE = ["C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe"].find(p => existsSync(p));

const MEASURE_FN = `(() => {
  const parseRGB = s => {
    const m = String(s).match(/rgba?\\(([^)]+)\\)/);
    if (!m) return null;
    const p = m[1].split(/[\\s,/]+/).filter(x => x !== "").map(Number);
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  };
  const ch = c => { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  const lum = ({ r, g, b }) => 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b);
  const over = (fg, bg) => ({ r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a),
                              b: fg.b * fg.a + bg.b * (1 - fg.a), a: 1 });
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b);
                            const hi = Math.max(l1, l2), lo = Math.min(l1, l2);
                            return (hi + 0.05) / (lo + 0.05); };
  const bgOf = el => {
    let n = el;
    while (n && n.nodeType === 1) {
      const c = parseRGB(getComputedStyle(n).backgroundColor);
      if (c && c.a > 0) {
        const under = n.parentElement ? bgOf(n.parentElement) : { r: 255, g: 255, b: 255, a: 1 };
        return c.a >= 1 ? { r: c.r, g: c.g, b: c.b, a: 1 } : over(c, under);
      }
      n = n.parentElement;
    }
    // 🔴 整条祖先链都没有不透明底色时**不许当成白底**：本应用把底色画在容器上，
    //    而 html/body 是 rgba(0,0,0,0)——首版就是在这里默认了白，把 3 处"不合格"算成了白色对比。
    return null;
  };
  const threshold = (px, w) => (px >= 24 || (px >= 18.66 && w >= 700)) ? 3.0 : 4.5;
  const rows = [];
  const walk = el => {
    let own = "";
    for (const kid of el.childNodes) if (kid.nodeType === 3) own += kid.nodeValue;
    own = own.trim();
    if (own) {
      const st = getComputedStyle(el);
      const rect = el.getBoundingClientRect();
      const visible = rect.width > 1 && rect.height > 1 && el.offsetParent !== null && st.visibility !== "hidden";
      if (visible && parseFloat(st.opacity) > 0.5) {
        const fg = parseRGB(st.color);
        if (fg) {
          const bgc = bgOf(el);
          const solid = fg.a >= 1 ? fg : (bgc ? over(fg, bgc) : fg);
          const px = parseFloat(st.fontSize), w = parseInt(st.fontWeight, 10) || 400;
          const need = threshold(px, w);
          const rr = bgc ? Math.round(ratio(solid, bgc) * 100) / 100 : null;
          const bgStr = bgc ? ('rgb(' + Math.round(bgc.r) + ',' + Math.round(bgc.g) + ',' + Math.round(bgc.b) + ')') : '底色取不到';
          rows.push({ tag: el.tagName.toLowerCase(), cls: (el.className || "").toString().slice(0, 70),
                      text: own.slice(0, 26), ratio: rr, need,
                      pass: rr === null ? null : (rr >= need - 1e-9), px: Math.round(px * 10) / 10, w,
                      fg: 'rgb(' + Math.round(solid.r) + ',' + Math.round(solid.g) + ',' + Math.round(solid.b) + ')',
                      bg: bgStr });
        }
      }
    }
    for (const kid of el.children) walk(kid);
  };
  walk(document.body);
  return rows;
})()`;

async function run() {
  const { tmpdir } = await import("node:os");
  const path = await import("node:path");
  const { spawn } = await import("node:child_process");
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const profile = tmpdir() + path.sep + `contrastprofile-${Date.now()}`;
  mkdirSync(profile, { recursive: true });
  const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${cdpPort}`,
    `--user-data-dir=${profile}`, "--disable-gpu", "--hide-scrollbars", "--no-first-run",
    "--window-size=1280,1500", "about:blank"], { stdio: "ignore" });

  let version = null;
  for (let i = 0; i < 40; i++) {
    try { version = await (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).json(); break; }
    catch { await sleep(500); }
  }
  if (!version) { console.log(`判读：连不上 CDP :${cdpPort} ⇒ RC=2`); edge.kill(); process.exitCode = 2; return; }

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

  // ---- C0 自检：手算的三组对，必须先证明尺子会数 ----
  if (argv.selfcheck) {
    await send("Page.navigate", { url: `${base}/?page=companion` });
    await sleep(2500);
    const plants = `(() => {
      const box = document.createElement("div");
      box.style.background = "#ffffff"; box.style.color = "#000000"; box.id = "sc-21";
      box.textContent = "黑字白底对照组 A";
      const b2 = box.cloneNode(true); b2.style.color = "#777777"; b2.id = "sc-448"; b2.textContent = "对照组 B 4.48";
      const b3 = box.cloneNode(true); b3.style.color = "#767676"; b3.id = "sc-454"; b3.textContent = "对照组 C 4.54";
      document.body.append(box, b2, b3); return 1; })()`;
    await ev(plants);
    const rows = await ev(MEASURE_FN);
    const want = [["黑字白底对照组", 21.0, true], ["对照组 B", 4.48, false], ["对照组 C", 4.54, true]];
    let bad = 0;
    for (const [label, exp, expPass] of want) {
      const r = rows.find(x => x.text.startsWith(label));
      if (!r) { console.log(`SELF-FAIL ${label}: 页面上找不到对照组节点`); bad++; continue; }
      const near = Math.abs(r.ratio - exp) <= 0.02;
      if (!near || r.pass !== expPass) {
        console.log(`SELF-FAIL ${label}: 期望 ${exp}(pass=${expPass}) 实得 ${r.ratio}(pass=${r.pass})`);
        bad++;
      } else console.log(`  ok ${label}: ${r.ratio} pass=${r.pass}`);
    }
    console.log(bad ? "判读：自检未过 ⇒ RC=1，不出产品数（C0）" : "selfcheck：三组手算对逐一对上（21.00 过 / 4.48 不过 / 4.54 过）");
    edge.kill(); process.exitCode = bad ? 1 : 0; return;
  }

  const tiers = [
    ["暗色 1280", "dark", 1280, 1500],
    ["亮色 1280", "light", 1280, 1500],
    ["暗色 390", "dark", 390, 844],
  ];
  let anyShort = false, anyFail = false;
  for (const [name, theme, w, h] of tiers) {
    await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: w < 500 });
    // 主题偏好先落进**应用自己的 origin**再导航：在 about:blank 上写 localStorage 清的是别的源（轮 154 踩过）
    await send("Page.navigate", { url: `${base}/?page=companion` });
    await sleep(1800);
    await ev(`(() => { localStorage.setItem("yanban-dark", "${theme === "dark" ? 1 : 0}"); return 1; })()`);
    await send("Page.navigate", { url: `${base}/?page=companion&dark=${theme === "dark" ? 1 : 0}` });
    await sleep(3000);
    const shape = await ev(`(() => { const de = document.documentElement;
      const f = getComputedStyle(de).filter || getComputedStyle(document.body).filter;
      return { htmlClass: de.className, filter: String(f).slice(0, 46) }; })()`);
    const rows = await ev(MEASURE_FN);
    const scored = (rows || []).filter(r => r.pass !== null);
    const unsure = (rows || []).length - scored.length;
    if (!rows || scored.length < minTexts) {
      console.log(`🔴 ${name}：可打分文本 ${scored.length} < ${minTexts}（总 ${rows ? rows.length : 0}，底色取不到 ${unsure}）`
        + `｜html.${shape.htmlClass}｜filter=${shape.filter} ⇒ 该档 RC=2（C1，不许读成"都合格"）`);
      anyShort = true; continue;
    }
    const fails = scored.filter(r => !r.pass);
    const grouped = new Map();
    for (const f of fails) {
      const key = `${f.tag}.${f.cls}|${f.fg}|${f.bg}|${f.need}`;
      const g = grouped.get(key) || { ...f, n: 0 };
      g.n++; grouped.set(key, g);
    }
    const worst = [...grouped.values()].sort((a, b) => a.ratio - b.ratio).slice(0, 8);
    const rate = ((scored.length - fails.length) / scored.length * 100);
    console.log(`${fails.length ? "🔴" : "✓"} ${name}：可打分 ${scored.length} 处（底色取不到 ${unsure}）`
      + `｜html.${shape.htmlClass}${shape.filter !== "none" ? `｜⚠ 有 filter：${shape.filter}——反相式暗色主题下 computed 色≠渲染色` : ""}`
      + `｜不合格 ${fails.length}（${distinct(worst)} 组类签名）｜合格率 ${rate.toFixed(1)}%`
      + `｜最低 ${Math.min(...scored.map(r => r.ratio)).toFixed(2)}`);
    for (const g of worst) {
      console.log(`    ${g.ratio.toFixed(2)} < ${g.need}｜${g.px}px/${g.w}｜${g.tag}.${g.cls.slice(0, 42)}｜字色 ${g.fg} 底色 ${g.bg}｜出现 ${g.n} 次｜例「${g.text}」`);
    }
    if (fails.length) anyFail = true;
  }
  const help = `修法提示：底色由祖先链的 background-color 合成；改前景类名比改底色安全（暗色里同一底色被多处共用）。`;
  if (anyShort) { console.log("判读：有档位没取到足够文本节点 ⇒ RC=2（C1）"); }
  else if (anyFail) { console.log(`判读：有不合格项 ⇒ RC=3（C2，读数有效）\n${help}`); }
  else { console.log(`判读：三档全部 ≥ 阈值 ⇒ RC=0（C3）`); }
  edge.kill();
  process.exitCode = anyShort ? 2 : (anyFail ? 3 : 0);
}

function distinct(x) { return x.length; }

// 派发放在最后：MEASURE_FN 是 const，早于它调用 run() 会撞在 TDZ 上（首跑就是这么红的）
if (!EDGE) { console.log("判读：找不到 Edge ⇒ RC=2"); process.exitCode = 2; }
else { await run(); }
