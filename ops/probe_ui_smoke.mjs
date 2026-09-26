// UI 回归门：headless Edge + CDP 走完核心链路并逐项断言，任一项不过 → 退出码 1。
// 前置：msedge --headless=new --remote-debugging-port=<port> --user-data-dir=<dir> --window-size=1440,900 <url>
// 用法：node 输出/scripts/probe_ui_smoke.mjs <port> <urlMatch> [输出png]
// 断言：①一条回复一个气泡 ②对比表出得来、有非「未知」格且带逐字出处 ③综述五节齐 + 逐节重写只动目标节
//       ④导图 SVG 真渲染且带被引权重 ⑤暗色开关改的是全局 html.dark
const port = process.argv[2] || "9333";
const want = process.argv[3] || "8041";

const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const page = list.find(t => t.type === "page" && t.url.includes(want));
if (!page) { console.error("没有目标页面"); process.exit(1); }

const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise(r => { ws.onopen = r; });
const pending = new Map();
const errors = [];
ws.onmessage = ev => {
  const m = JSON.parse(ev.data);
  if (m.method === "Runtime.exceptionThrown") {
    const d = m.params?.exceptionDetails;
    errors.push(`JS异常: ${d?.exception?.description || d?.text || ""}`.slice(0, 300));
  } else if (m.method === "Log.entryAdded" && m.params?.entry?.level === "error") {
    errors.push(`控制台: ${m.params.entry.text}`.slice(0, 300));
  }
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
};
let seq = 0;
const cdp = (method, params = {}) => new Promise(res => {
  const id = ++seq;
  pending.set(id, res);
  ws.send(JSON.stringify({ id, method, params }));
});

const results = [];
async function check(name, fn, judge = s => s.includes("true")) {
  const out = await cdp("Runtime.evaluate",
    { expression: `(${fn})()`, returnByValue: true, awaitPromise: true });
  const v = out.result?.result?.value ?? `ERR ${out.exceptionDetails?.exception?.description || ""}`;
  const s = typeof v === "string" ? v : JSON.stringify(v);
  const ok = !!judge(s);
  results.push({ name, ok, s });
  console.log(`${ok ? "✓" : "✗"} ${name}: ${s.slice(0, 230)}`);
  return s;
}

await cdp("Page.enable");
await cdp("Runtime.enable");
await cdp("Log.enable");
await cdp("Emulation.setDeviceMetricsOverride",
  { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

// ── 1 发一句话 ────────────────────────────────────────────────────────
await check("发送", () => {
  const el = document.querySelector('input[placeholder*="说说"]');
  const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
  set.call(el, "我想做多模态钓鱼网站检测，第一次做科研，深度学习学过一点，"
    + "目标三个月内发一篇 SCI，只看 2020 年以后的开放获取论文，我有两块 3080");
  el.dispatchEvent(new Event("input", { bubbles: true }));
  const b = [...document.querySelectorAll("button")].find(x => x.textContent.trim() === "发送");
  b.click();
  return "ok sent=true";
});

// ── 2 等论文卡 + 流结束，断言一条回复只有一个气泡 ──────────────────────
await check("气泡数=1", async () => {
  const t0 = Date.now();
  while (Date.now() - t0 < 150000) {
    const papers = document.querySelectorAll("[id^=paper-]").length;
    const streaming = document.body.innerText.includes("研伴在想");
    if (papers > 0 && !streaming) {
      await new Promise(r => setTimeout(r, 1200));
      if (!document.body.innerText.includes("研伴在想")) {
        const box = document.querySelector(".flex-1.space-y-3.overflow-y-auto");
        // 按结构数：助手气泡是 justify-start 的行（用户气泡是 justify-end），不依赖回复措辞
        const asst = [...(box ? box.children : [])].filter(d => d.classList.contains("justify-start")).length;
        return JSON.stringify({ papers, asstBubbles: asst, 判定: asst === 1 });
      }
    }
    await new Promise(r => setTimeout(r, 2000));
  }
  return "超时：没等到回复结束";
}, s => s.includes('"判定":true'));

// ── 3 对比表：出表、有非未知格、格子带逐字出处 ─────────────────────────
await check("对比表", async () => {
  const b = [...document.querySelectorAll("button")].find(x => x.textContent.trim() === "跨论文对比表");
  if (!b) return "找不到对比表按钮";
  b.click();
  const t0 = Date.now();
  while (Date.now() - t0 < 150000) {
    const tbl = document.querySelector("table");
    if (tbl) {
      const cells = [...tbl.querySelectorAll("tbody td")].slice(1);
      const filled = cells.filter(td => td.textContent.trim() && !/^未知$/.test(td.textContent.trim())).length;
      const sourced = cells.filter(td => {
        const t = td.getAttribute("title") || "";
        return t.length > 3 && t !== "无逐字出处";
      }).length;
      if (filled > 0) {
        // 模型偶尔返回标量答案（没有逐字出处），那 7 格只过数值/专名启发式——如实报比例，不假装全有出处
        const ratio = sourced / filled;
        return JSON.stringify({ rows: tbl.querySelectorAll("tbody tr").length, filled, sourced,
          出处比例: Math.round(ratio * 100) + "%", 判定: ratio >= 0.6 });
      }
    }
    await new Promise(r => setTimeout(r, 3000));
  }
  return "对比表没出内容";
}, s => s.includes('"判定":true'));

// ── 4 综述：五节齐 + 每节有重写按钮 ───────────────────────────────────
await check("综述生成", async () => {
  const b = [...document.querySelectorAll("button")].find(x => x.textContent.trim() === "生成综述报告");
  if (!b) return "找不到生成综述报告按钮";
  b.click();
  const secs = () => [...document.querySelectorAll(".report-view > div[data-section]")]
    .filter(d => d.dataset.section);
  const reportDraftLen = () => {
    const hint = [...document.querySelectorAll("div")]
      .find(d => (d.textContent || "").trim().startsWith("草稿实时吐出"));
    const box = hint ? hint.parentElement.querySelector(".report-prose") : null;
    return box ? box.textContent.trim().length : 0;
  };
  const t0 = Date.now();
  let firstDraft = 0;
  while (Date.now() - t0 < 300000) {
    if (!firstDraft && reportDraftLen() >= 40) firstDraft = Date.now() - t0;
    const list = secs();
    const btns = [...document.querySelectorAll("button")].filter(x => x.textContent.trim() === "重写这节");
    if (list.length >= 5 && btns.length >= 3) {
      return JSON.stringify({ sections: list.length, rewriteBtns: btns.length,
        首段草稿毫秒: firstDraft || null, 定稿毫秒: Date.now() - t0,
        判定: true, headList: list.map(d => d.dataset.section) });
    }
    await new Promise(r => setTimeout(r, 800));   // 密一点才量得出"首个草稿字"的延迟
  }
  // 分清"慢"和"坏"：按钮还写着「写作中…」说明请求仍未返回，不是渲染挂了
  const stillBusy = !![...document.querySelectorAll("button")].find(x => /写作中|抽取中/.test(x.textContent));
  const shownErr = [...document.querySelectorAll("div")]
    .map(d => (d.textContent || "").trim())
    .find(t => t.startsWith("综述没写成") || t.startsWith("这一节没改成")) || "";
  return `超时：节=${secs().length} 重写按钮=${[...document.querySelectorAll("button")].filter(x => x.textContent.trim() === "重写这节").length} 请求仍在飞行中=${stillBusy} 界面报错=${shownErr.slice(0, 120)}`;
}, s => s.includes('"判定":true'));

// ── 5 逐节重写：只有目标节变，其余节逐字不变 ──────────────────────────
await check("逐节重写", async () => {
  const wrappers = () => [...document.querySelectorAll(".report-view > div[data-section]")];
  const texts = () => wrappers().map(w => w.textContent.trim().slice(0, 400));
  const before = texts();
  const idx = wrappers().findIndex(w => (w.dataset.section || "").includes("方法对比"));
  if (idx < 0) return "没有方法对比节";
  const row = wrappers()[idx];
  const input = row.querySelector("input");
  if (input) {
    const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
    set.call(input, "把每条方法的数据集与指标写清楚");
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }
  const btn = [...row.querySelectorAll("button")].find(x => x.textContent.trim() === "重写这节");
  if (!btn) return "目标节没有重写按钮";
  btn.click();
  const t0 = Date.now();
  while (Date.now() - t0 < 200000) {
    const after = texts();
    if (after.length === before.length && after[idx] && after[idx] !== before[idx]) {
      const othersSame = after.every((t, i) => i === idx || t === before[i]);
      return JSON.stringify({ changedSection: wrappers()[idx].dataset.section, othersSame,
        判定: othersSame });
    }
    await new Promise(r => setTimeout(r, 4000));
  }
  return `超时：节数 ${before.length}→${texts().length}，目标节内容没变`;
}, s => s.includes('"判定":true'));

// ── 6 导图：SVG 真渲染 + 被引权重 ─────────────────────────────────────
await check("导图渲染", async () => {
  const click = t => { const b = [...document.querySelectorAll("button")].find(x => x.textContent.trim() === t); if (b) b.click(); return !!b; };
  click("导图·工具");
  await new Promise(r => setTimeout(r, 600));
  click("导图");
  const t0 = Date.now();
  while (Date.now() - t0 < 60000) {
    const svg = document.querySelector("div.overflow-auto svg");
    const txt = document.body.innerText;
    if (svg && /图上 \d+\/\d+ 篇/.test(txt)) {
      return JSON.stringify({ svgNodes: svg.querySelectorAll("g").length,
        stats: (txt.match(/图上 [0-9]+\/[0-9]+ 篇[^\n]*/) || [""])[0],
        cited: (txt.match(/被引\d+/g) || []).slice(0, 3).join(" "), 判定: true });
    }
    await new Promise(r => setTimeout(r, 3000));
  }
  return `超时：svg=${!!svg}`;
}, s => s.includes('"判定":true'));

// ── 8 记忆抽屉：写一条显式笔记 → 出现在清单 → 删除后消失 ───────────────
await check("记忆抽屉", async () => {
  const click = t => { const b = [...document.querySelectorAll("button")].find(x => x.textContent.trim() === t); if (b) b.click(); return !!b; };
  if (!click("记忆")) return "找不到记忆标签页";
  await new Promise(r => setTimeout(r, 1200));
  if (!document.body.innerText.includes("告诉研伴一件要记住的事")) return "记忆面板没渲染出来";
  const probe = "回归门自动写入的笔记 " + Date.now();
  const input = [...document.querySelectorAll("input")].find(i => (i.placeholder || "").includes("导师只认"));
  if (!input) return "找不到写入框";
  const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
  set.call(input, probe);
  input.dispatchEvent(new Event("input", { bubbles: true }));
  await new Promise(r => setTimeout(r, 200));
  [...document.querySelectorAll("button")].find(x => x.textContent.trim() === "记住").click();
  const t0 = Date.now();
  let listed = false;
  while (Date.now() - t0 < 30000) {
    if (document.body.innerText.includes(probe)) { listed = true; break; }
    await new Promise(r => setTimeout(r, 1500));
  }
  if (!listed) return "写入后清单里找不到这条";
  const card = [...document.querySelectorAll("div")].find(d => d.textContent.trim().startsWith("你让我记住") && d.textContent.includes(probe));
  const del = card && [...card.querySelectorAll("button")].find(x => x.textContent.trim() === "删除");
  if (!del) return "这条笔记没有删除按钮";
  del.click();
  await new Promise(r => setTimeout(r, 3000));
  const gone = !document.body.innerText.includes(probe);
  return JSON.stringify({ listed, deletable: true, goneAfterDelete: gone, 判定: gone });
}, s => s.includes('"判定":true'));

// ── 7 暗色：开关改的是全局 html.dark ──────────────────────────────────
await check("暗色开关", async () => {
  const before = document.documentElement.classList.contains("dark");
  const b = [...document.querySelectorAll("button")].find(x => /暗色模式|浅色模式/.test(x.textContent));
  if (!b) return "找不到暗色开关";
  b.click();
  await new Promise(r => setTimeout(r, 800));
  const after = document.documentElement.classList.contains("dark");
  return JSON.stringify({ before, after, toggled: before !== after, 判定: before !== after });
}, s => s.includes('"判定":true'));

// ── 9 状态机可见：交付综述后，顶部八态进度条应走到「交付 8/8」 ──────────
await check("状态机可见", () => {
  const strip = [...document.querySelectorAll("header div")].find(d => /第 \d\/8 步/.test(d.textContent || ""));
  if (!strip) return "顶部没有八态进度条";
  const active = [...strip.querySelectorAll("span")].filter(s => s.className.includes("bg-primary-600"))
    .map(s => s.textContent.trim());
  const step = (strip.textContent.match(/第 (\d)\/8 步/) || [])[1];
  return JSON.stringify({ step, active, 判定: step === "8" && active.join("") === "交付" });
}, s => s.includes('"判定":true'));

if (process.argv[4]) {
  const shot = await cdp("Page.captureScreenshot", { format: "png" });
  if (shot.result?.data) {
    (await import("node:fs")).writeFileSync(process.argv[4], Buffer.from(shot.result.data, "base64"));
    console.log("截图已存 " + process.argv[4]);
  }
}
ws.close();
const bad = results.filter(r => !r.ok).map(r => r.name);
if (errors.length) console.log("\n页面报错（去重后最多 6 条）:\n" + [...new Set(errors)].slice(0, 6).join("\n"));
console.log(`\n共 ${results.length} 项，失败 ${bad.length} 项${bad.length ? "：" + bad.join("、") : ""}`);
console.log("VERDICT=" + (bad.length ? "RED" : "GREEN"));
process.exit(bad.length ? 1 : 0);
