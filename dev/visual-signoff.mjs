/**
 * Visual sign-off sheet builder: turn a directory of review PNGs into ONE self-contained HTML page
 * where a human can tick pass/fail per frame and export the verdict as JSON.
 *
 * The machine side (pixel readings, DOM probes) stays authoritative for facts; the human side is
 * authoritative for "does this look right". This tool never fills in a human verdict by itself.
 *
 * Usage: node dev/visual-signoff.mjs <reviewDir> [--out <dir>] [--title <text>]
 */
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { join, extname, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const argv = process.argv.slice(2)
const arg = (name, fallback) => { const i = argv.indexOf(name); return i >= 0 ? argv[i + 1] : fallback }

const reviewDir = argv[0] && !argv[0].startsWith('--') ? argv[0] : null
if (!reviewDir) throw new Error('usage: node dev/visual-signoff.mjs <reviewDir> [--out <dir>] [--title <text>]')
const outDir = resolve(root, arg('--out', join('artifacts', `${new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')}-visual-signoff`)))
const title = arg('--title', '研伴 · 画面签收表')
mkdirSync(outDir, { recursive: true })

const EXT = new Set(['.png', '.jpg', '.jpeg', '.webp'])
function walk(dir, out = []) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name)
    if (entry.isDirectory()) walk(full, out)
    else if (EXT.has(extname(entry.name).toLowerCase())) out.push(full)
  }
  return out
}

const files = walk(resolve(root, reviewDir)).sort()
if (files.length === 0) throw new Error(`no images found under ${reviewDir}`)

const sha256 = buf => createHash('sha256').update(buf).digest('hex')
const items = files.map(file => {
  const buf = readFileSync(file)
  const id = relative(resolve(root, reviewDir), file).replace(/\\/g, '/')
  return {
    id,
    file: id,
    bytes: buf.length,
    sha256: sha256(buf),
  }
})
const frameSetSha256 = sha256(items.map(item => `${item.id} ${item.sha256}`).join('\n'))
const storageKey = `yanban-visual-signoff-v2:${frameSetSha256}`
// Copy the images next to the sheet so it works from any location (file:// with relative paths).
for (const item of items) {
  const dest = join(outDir, item.file)
  mkdirSync(join(dest, '..'), { recursive: true })
  writeFileSync(dest, readFileSync(join(resolve(root, reviewDir), item.id)))
}

const html = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${title}</title>
<style>
  :root { color-scheme: light dark; }
  body { font: 15px/1.5 system-ui, "Segoe UI", "Microsoft YaHei", sans-serif; margin: 0; padding: 20px 24px 64px; }
  h1 { font-size: 20px; margin: 0 0 4px; }
  .meta { opacity: .75; font-size: 13px; margin-bottom: 14px; }
  .bar { position: sticky; top: 0; background: Canvas; padding: 10px 0; border-bottom: 1px solid rgba(128,128,128,.35); margin-bottom: 18px; z-index: 5; }
  .bar button { font: inherit; padding: 7px 14px; margin-right: 8px; cursor: pointer; }
  .card { border: 1px solid rgba(128,128,128,.35); border-radius: 8px; padding: 12px; margin: 0 0 18px; }
  .card h2 { font-size: 15px; margin: 0 0 4px; word-break: break-all; }
  .card .sub { font-size: 12px; opacity: .7; margin-bottom: 8px; }
  .card img { max-width: 100%; border: 1px solid rgba(128,128,128,.35); border-radius: 4px; display: block; }
  .verdict { display: flex; gap: 14px; align-items: center; margin-top: 10px; flex-wrap: wrap; }
  .verdict label { display: inline-flex; gap: 5px; align-items: center; cursor: pointer; }
  .verdict input[type=note] { flex: 1 1 260px; padding: 6px 8px; font: inherit; }
  .status { font-weight: 600; }
  .done { background: #1b7f3b; color: #fff; padding: 2px 9px; border-radius: 999px; }
  .bad { background: #b3261e; color: #fff; padding: 2px 9px; border-radius: 999px; }
  .pend { background: #8a6d1f; color: #fff; padding: 2px 9px; border-radius: 999px; }
</style>
</head>
<body>
<h1>${title}</h1>
<div class="meta">共 ${items.length} 帧，来源 <code>${reviewDir}</code>。逐帧看图后选「通过 / 有问题 / 跳过」，再点「导出 JSON」把结论保存到剪贴板或下载文件。机器读数（像素、DOM 探针）另见各自证据文件；本表只记录人的目视结论。</div>
<div class="bar">
  <button id="allPass">全部标为通过（确认已逐帧看过后再点）</button>
  <button id="export">导出 JSON</button>
  <span id="count" class="status"></span>
</div>
<div id="list"></div>
<script>
const ITEMS = ${JSON.stringify(items.map(i => ({ id: i.id, file: i.file, bytes: i.bytes, sha256: i.sha256 })))};
const FRAME_SET_SHA256 = ${JSON.stringify(frameSetSha256)};
const KEY = ${JSON.stringify(storageKey)};
const saved = JSON.parse(localStorage.getItem(KEY) || '{}');
const state = {};
function validState(it, value){
  return value && value.sha256 === it.sha256 && value.bytes === it.bytes ? value : null;
}
for (const it of ITEMS) {
  const value = validState(it, saved[it.id]);
  if (value) state[it.id] = value;
}
const list = document.getElementById('list');
function esc(s){return String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function badge(v){ return v === 'pass' ? '<span class="status done">通过</span>' : v === 'issue' ? '<span class="status bad">有问题</span>' : '<span class="status pend">未判定</span>'; }
function render(){
  list.innerHTML = ITEMS.map((it, i) => {
    const st = state[it.id] || {};
    return '<section class="card" data-i="'+i+'">'
      + '<h2>'+ (i+1) + '. ' + esc(it.id) + '</h2>'
      + '<div class="sub">'+ it.bytes + ' B · sha256 '+ it.sha256.slice(0,16) + '…</div>'
      + '<img loading="lazy" src="'+ esc(it.file) + '" alt="'+ esc(it.id) +'">'
      + '<div class="verdict">'
      + '<label><input type="radio" name="v'+i+'" value="pass"> 通过</label>'
      + '<label><input type="radio" name="v'+i+'" value="issue"> 有问题</label>'
      + '<label><input type="radio" name="v'+i+'" value="skip"> 跳过</label>'
      + badge(st.verdict)
      + '<input type="note" placeholder="问题说明（可选）" value="'+ esc(st.note || '') +'">'
      + '</div></section>';
  }).join('');
  for (const el of list.querySelectorAll('section.card')) {
    const i = +el.dataset.i, it = ITEMS[i], st = state[it.id] || {};
    el.querySelectorAll('input[type=radio]').forEach(r => {
      if ((st.verdict || '') === r.value) r.checked = true;
      r.addEventListener('change', () => { state[it.id] = { ...(state[it.id]||{}), verdict: r.value, sha256: it.sha256, bytes: it.bytes }; save(); render(); });
    });
    const note = el.querySelector('input[type=note]');
    note.addEventListener('input', () => { state[it.id] = { ...(state[it.id]||{}), note: note.value, sha256: it.sha256, bytes: it.bytes }; save(); });
  }
  update();
}
function save(){ localStorage.setItem(KEY, JSON.stringify(state)); }
function update(){
  const judged = ITEMS.filter(it => (state[it.id]||{}).verdict && state[it.id].verdict !== 'skip').length;
  const issues = ITEMS.filter(it => (state[it.id]||{}).verdict === 'issue').length;
  document.getElementById('count').innerHTML = '已判定 '+judged+' / '+ITEMS.length+'（有问题 '+issues+'）';
}
document.getElementById('allPass').addEventListener('click', () => {
  if (!confirm('确认已逐帧看过全部 '+ITEMS.length+' 帧？')) return;
  ITEMS.forEach(it => { state[it.id] = { ...(state[it.id]||{}), verdict: 'pass', sha256: it.sha256, bytes: it.bytes }; });
  save(); render();
});
document.getElementById('export').addEventListener('click', async () => {
  const stale = ITEMS.filter(it => state[it.id] && !validState(it, state[it.id]));
  if (stale.length) throw new Error('签收状态与当前帧哈希不一致：' + stale.map(it => it.id).join(', '));
  const payload = {
    title: ${JSON.stringify(title)},
    source: ${JSON.stringify(reviewDir)},
    frameSetSha256: FRAME_SET_SHA256,
    exportedAt: new Date().toISOString(),
    items: ITEMS.map(it => ({ id: it.id, sha256: it.sha256, bytes: it.bytes, verdict: (state[it.id]||{}).verdict || 'pending', note: (state[it.id]||{}).note || '' })),
  };
  const text = JSON.stringify(payload, null, 2);
  const blob = new Blob([text], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'visual-signoff.json'; a.click();
  try { await navigator.clipboard.writeText(text); document.getElementById('count').innerHTML += '（已复制到剪贴板）'; } catch (e) {}
});
render();
</script>
</body>
</html>
`
writeFileSync(join(outDir, 'signoff.html'), html, 'utf8')
const index = {
  title,
  source: reviewDir,
  generatedAt: new Date().toISOString(),
  frameCount: items.length,
  frameSetSha256,
  storageKey,
  frames: items,
  humanVerdict: 'pending_user_signoff',
  note: 'This sheet preserves a separate human visual verdict and is never auto-filled. Agent Read-tool reviews, where performed, are recorded in the corresponding acceptance evidence.',
}
writeFileSync(join(outDir, 'signoff-index.json'), JSON.stringify(index, null, 2), 'utf8')
console.log(`SIGNOFF_DIR=${outDir}`)
console.log(`FRAMES=${items.length} HTML=${join(outDir, 'signoff.html')}`)
