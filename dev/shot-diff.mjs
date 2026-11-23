/**
 * Shot diff: compare two PNG renders pixel by pixel and report the differing-pixel bounding box.
 *
 * Why: the post images (public/shots) ship with the site, so they must correspond to the published
 * build. When only a version string changed, the honest claim is "the frames are identical except
 * the version badge". This tool turns that claim into a measurement: differing pixel count and the
 * bounding box of the differences, optionally checked against an expected region (e.g. the DOM
 * bounding box of the version badge).
 *
 * Decoding uses the local Edge canvas (no ImageMagick on this host) and the comparison runs in the
 * page, so no image bytes are written anywhere.
 *
 * Usage:
 *   node dev/shot-diff.mjs --a <a.png> --b <b.png> [--expect <x,y,w,h>] [--label <text>]
 * Exit code: 0 when the differences are confined to the expected region (or no region was given),
 *             1 when differences fall outside it, 2 when the inputs cannot be compared.
 */
import { chromium } from 'playwright-core'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'

const argv = process.argv.slice(2)
const arg = name => { const i = argv.indexOf(name); return i >= 0 ? argv[i + 1] : null }
const aPath = arg('--a')
const bPath = arg('--b')
const expectRaw = arg('--expect')
const label = arg('--label') ?? 'shot-diff'
if (!aPath || !bPath) {
  console.error('usage: node dev/shot-diff.mjs --a <a.png> --b <b.png> [--expect x,y,w,h] [--label text]')
  process.exit(2)
}
const expect = expectRaw
  ? (([x, y, w, h]) => ({ x, y, w, h }))(expectRaw.split(',').map(Number))
  : null

const EDGE_CANDIDATES = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
]
const edge = EDGE_CANDIDATES.find(p => existsSync(p))
if (!edge) { console.error('no local Edge executable found'); process.exit(2) }

const toDataUrl = p => `data:image/png;base64,${readFileSync(resolve(p)).toString('base64')}`

const browser = await chromium.launch({ headless: true, executablePath: edge })
let result
try {
  const page = await browser.newPage()
  result = await page.evaluate(async ({ aSrc, bSrc }) => {
    const load = async src => {
      const img = new Image()
      img.src = src
      await img.decode()
      const c = document.createElement('canvas')
      c.width = img.naturalWidth
      c.height = img.naturalHeight
      const ctx = c.getContext('2d', { willReadFrequently: true })
      ctx.drawImage(img, 0, 0)
      return { w: c.width, h: c.height, data: ctx.getImageData(0, 0, c.width, c.height).data }
    }
    const a = await load(aSrc)
    const b = await load(bSrc)
    if (a.w !== b.w || a.h !== b.h) return { comparable: false, reason: `size mismatch ${a.w}x${a.h} vs ${b.w}x${b.h}` }
    let diff = 0
    let minX = Infinity, minY = Infinity, maxX = -1, maxY = -1
    for (let y = 0; y < a.h; y++) {
      for (let x = 0; x < a.w; x++) {
        const i = (y * a.w + x) * 4
        if (a.data[i] !== b.data[i] || a.data[i + 1] !== b.data[i + 1] || a.data[i + 2] !== b.data[i + 2] || a.data[i + 3] !== b.data[i + 3]) {
          diff++
          if (x < minX) minX = x
          if (y < minY) minY = y
          if (x > maxX) maxX = x
          if (y > maxY) maxY = y
        }
      }
    }
    return {
      comparable: true,
      width: a.w,
      height: a.h,
      totalPixels: a.w * a.h,
      differingPixels: diff,
      differingRatio: diff / (a.w * a.h),
      bbox: diff ? { x: minX, y: minY, w: maxX - minX + 1, h: maxY - minY + 1 } : null,
    }
  }, { aSrc: toDataUrl(aPath), bSrc: toDataUrl(bPath) })
} finally {
  await browser.close()
}

const out = { label, a: aPath, b: bPath, expect, ...result }
if (result.comparable && expect && result.bbox) {
  const b = result.bbox
  const inside = b.x >= expect.x && b.y >= expect.y && b.x + b.w <= expect.x + expect.w && b.y + b.h <= expect.y + expect.h
  out.differencesConfinedToExpectedRegion = inside
} else if (result.comparable && expect) {
  out.differencesConfinedToExpectedRegion = true // no differing pixels at all
  out.note = 'frames are pixel-identical'
}
console.log(JSON.stringify(out, null, 2))
writeFileSync(resolve(`${aPath}.${label}.diff.json`), JSON.stringify(out, null, 2), 'utf8')
if (!result.comparable) process.exit(2)
process.exit(out.differencesConfinedToExpectedRegion === false ? 1 : 0)
