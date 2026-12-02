// AIC 版体验硬指标现读：LCP、传输字节、文本对比度、390 视口下的可点尺寸。
// 为什么要单独一个仪器而不是"看着挺快"：答辩里能引用的只有可复算的数，
// 而对比度和 44px 这类缺陷在肉眼下经常看不出来（本项目已实测踩过两次）。
//
// 跑法（在 yanban/webui 下，dist 必须是待上线那次构建）：
//   PLAYWRIGHT_MODULE=<playwright-core 路径> node fixtures/finals_ux_audit.mjs
// 输出：AIC_UX_OUT（默认 C:/Users/Public/yb_ux_audit）/ux-audit.json + 控制台逐路由读数

const fs = require("node:fs/promises");
const path = require("node:path");
const { createServer } = require("node:http");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright-core");

const dist = path.resolve(process.env.AIC_DIST || path.join(__dirname, "../dist"));
const outDir = process.env.AIC_UX_OUT || "C:/Users/Public/yb_ux_audit";
const routes = ["?page=companion", "?page=sample", "?page=protocol", "?page=library", "?page=defense"];
const mime = { ".html": "text/html", ".js": "application/javascript", ".css": "text/css", ".png": "image/png", ".svg": "image/svg+xml", ".ico": "image/x-icon" };

function assetsServer() {
  const server = createServer(async (req, res) => {
    const url = new URL(req.url, "http://127.0.0.1");
    const rel = url.pathname === "/" ? "index.html" : url.pathname.replace(/^\/+/, "");
    try {
      const bytes = await fs.readFile(path.join(dist, rel));
      res.writeHead(200, { "Content-Type": mime[path.extname(rel)] || "application/octet-stream", "Content-Length": bytes.length });
      res.end(bytes);
    } catch { res.writeHead(404).end(); }
  });
  return new Promise(r => server.listen(0, "127.0.0.1", () => r({ server, origin: `http://127.0.0.1:${server.address().port}` })));
}

const inPage = async () => {
  const lum = c => {
    const [r, g, b] = c.map(v => { const x = v / 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const parse = s => (s.match(/[\d.]+/g) || []).slice(0, 3).map(Number);
  const bgOf = el => {
    for (let n = el; n; n = n.parentElement) {
      const c = getComputedStyle(n);
      const rgb = parse(c.backgroundColor);
      if (rgb.length === 3 && (c.backgroundColor.includes("rgb") ? parse(c.backgroundColor)[3] === undefined : true) && !(rgb[0] === 0 && rgb[1] === 0 && rgb[2] === 0 && /rgba\(0, 0, 0, 0\)/.test(c.backgroundColor))) return rgb;
    }
    return [255, 255, 255];
  };
  const texts = [];
  for (const el of document.querySelectorAll("body *")) {
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const fg = parse(getComputedStyle(el).color);
    const bg = bgOf(el);
    const [l1, l2] = [lum(fg), lum(bg)].sort((a, b) => b - a);
    texts.push({ tag: el.tagName, cls: String(el.className).slice(0, 40), size: parseFloat(getComputedStyle(el).fontSize),
                 ratio: +((l1 + 0.05) / (l2 + 0.05)).toFixed(2), fg: `rgb(${fg})`, bg: `rgb(${bg})`,
                 sample: el.textContent.trim().slice(0, 24) });
  }
  const taps = [];
  let inlineExempt = 0;
  for (const el of document.querySelectorAll("a,button,input,select,textarea,[role=button],[tabindex]")) {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const display = getComputedStyle(el).display;
    // 控件被 <label> 包着时，可点区域是整条 label（13px 的复选框一点就中），
    // 不这样算会把仪器自己的口径当成产品缺陷。
    const label = el.closest("label");
    const box = label ? label.getBoundingClientRect() : r;
    if (display.startsWith("inline") && el.tagName === "A") { inlineExempt += 1; continue; }
    if (box.height < 44 || box.width < 44) taps.push({ tag: el.tagName, h: Math.round(box.height), w: Math.round(box.width),
      aa: box.height < 24 || box.width < 24, via: label ? "label" : "self",
      label: (el.getAttribute("aria-label") || (label ? label.textContent : el.textContent) || el.type || "").trim().slice(0, 28) });
  }
  const paint = performance.getEntriesByType("paint").map(p => ({ name: p.name, at: +p.startTime.toFixed(1) }));
  // getEntriesByType("largest-contentful-paint") 在没有 buffered observer 时是空的，
  // 于是 LCP 永远读成 null——那是仪器不会量，不是页面没有。
  const lcp = await new Promise(res => {
    let done = false;
    let po = null;
    try {
      po = new PerformanceObserver(list => {
        const e = list.getEntries().slice(-1)[0];
        if (e && !done) {
          done = true;
          po.disconnect();
          res({ at: +e.startTime.toFixed(1), size: e.size, tag: e.element ? e.element.tagName : null });
        }
      });
      po.observe({ type: "largest-contentful-paint", buffered: true });
    } catch { res(null); }
    setTimeout(() => { if (!done) res(null); }, 2000);
  });
  return { texts, taps, inlineExempt, paint, lcp,
           docScrollWidth: document.documentElement.scrollWidth, viewport: innerWidth };
};

(async () => {
  await fs.mkdir(outDir, { recursive: true });
  // AIC_ORIGIN 用于对着线上跑（取真实内容态）；不设则服务本地 dist（取待上线构建）
  const external = process.env.AIC_ORIGIN || null;
  let server = null, origin = external;
  if (!origin) { await fs.access(path.join(dist, "index.html")); ({ server, origin } = await assetsServer()); }
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  const report = { builtAt: new Date().toISOString(), target: origin || dist, routes: {} };
  try {
    for (const route of routes) {
      for (const width of [1366, 390]) {
        const ctx = await browser.newContext({ viewport: { width, height: width === 390 ? 844 : 900 } });
        const page = await ctx.newPage();
        const bytes = { total: 0, count: 0, byType: {} };
        page.on("response", async res => {
          try {
            const len = Number(res.headers()["content-length"] || 0);
            if (len) { bytes.total += len; bytes.count += 1; const t = res.request().resourceType(); bytes.byType[t] = (bytes.byType[t] || 0) + len; }
          } catch { /* 单条响应读不到长度不影响其余 */ }
        });
        await page.goto(`${origin}/${route}${width === 390 ? "&dark=1" : ""}`, { waitUntil: "networkidle" });
        await page.addStyleTag({ content: "*,*::before,*::after{animation:none!important;transition:none!important}" });
        await page.waitForTimeout(400);
        const dom = await page.evaluate(inPage);
        const small = dom.texts.filter(t => t.size < 18.66 && t.ratio < 4.5);
        const large = dom.texts.filter(t => t.size >= 18.66 && t.ratio < 3);
        const key = `${route}@${width}`;
        const aa = dom.taps.filter(t => t.aa).length;
        report.routes[key] = { bytes, fcp: dom.paint.find(p => p.name === "first-contentful-paint")?.at ?? null,
          lcp: dom.lcp, overflow: dom.docScrollWidth > width, textNodes: dom.texts.length,
          inlineExempt: dom.inlineExempt, tapUnder24: aa,
          contrastFails: [...small, ...large].slice(0, 12), tapFails: dom.taps.slice(0, 12) };
        const r = report.routes[key];
        console.log(`${key} bytes=${r.bytes.total} res=${r.bytes.count} fcp=${r.fcp} lcp=${r.lcp ? r.lcp.at + "ms/" + r.lcp.tag : "未量到"} overflow=${r.overflow} `
          + `contrast<AA=${r.contrastFails.length} tap<44=${r.tapFails.length} tap<24(WCAG2.5.8红)=${r.tapUnder24} 内联豁免=${r.inlineExempt}`);
        for (const t of r.contrastFails.slice(0, 4)) console.log(`   对比度 ${t.ratio} ${t.size}px ${t.tag} "${t.sample}" ${t.fg} on ${t.bg}`);
        for (const t of r.tapFails.slice(0, 4)) console.log(`   可点 ${t.w}x${t.h} ${t.tag} "${t.label}"`);
        await ctx.close();
      }
    }
  } finally { await browser.close(); server?.close(); }
  await fs.writeFile(path.join(outDir, "ux-audit.json"), JSON.stringify(report, null, 2), "utf8");
  console.log(`UX_AUDIT_JSON ${path.join(outDir, "ux-audit.json")}`);
})();
