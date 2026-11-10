import { writeFile, rename, rm } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'

const IDS = ['2210.03629', '2303.11366', '2302.04761', '2304.03442']
const FETCH_URL = 'https://export.arxiv.org/api/query?id_list=2210.03629,2303.11366,2302.04761,2304.03442&max_results=4'
const demoDirectory = fileURLToPath(new URL('../src/demo/', import.meta.url))

function decodeXml(value) {
  return value.replace(/&(?:#(\d+)|#x([\da-f]+)|amp|lt|gt|quot|apos);/gi, (entity, decimal, hex) => {
    if (decimal) return String.fromCodePoint(Number(decimal))
    if (hex) return String.fromCodePoint(Number.parseInt(hex, 16))
    return { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&apos;': "'" }[entity.toLowerCase()] ?? entity
  })
}

function tag(entry, name) {
  const match = entry.match(new RegExp(`<(?:[\\w]+:)?${name}(?:\\s[^>]*)?>([\\s\\S]*?)<\\/(?:[\\w]+:)?${name}>`))
  return match ? decodeXml(match[1]).trim() : ''
}

function parsePaper(entry) {
  const arxivUrl = tag(entry, 'id').replace(/^http:/, 'https:')
  const id = IDS.find(candidate => arxivUrl.includes(`/abs/${candidate}v`))
  if (!id) throw new Error(`unexpected_arxiv_entry: ${arxivUrl}`)
  return {
    id,
    title: tag(entry, 'title'),
    abstract: tag(entry, 'summary'),
    authors: [...entry.matchAll(/<author>\s*<name>([\s\S]*?)<\/name>\s*<\/author>/g)]
      .map(match => decodeXml(match[1]).trim()),
    year: Number(tag(entry, 'published').slice(0, 4)) || null,
    doi: tag(entry, 'doi') || null,
    url: arxivUrl,
  }
}

async function main() {
  const response = await fetch(FETCH_URL, { signal: AbortSignal.timeout(20_000) })
  if (!response.ok) throw new Error(`arxiv_http_${response.status}`)
  const xml = await response.text()
  const entries = [...xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)]
  const papers = entries.map(match => parsePaper(match[1]))
  const byId = new Map(papers.map(paper => [paper.id, paper]))
  if (papers.length !== IDS.length || byId.size !== IDS.length
    || papers.some(paper => !paper.title || !paper.abstract || !paper.url)) {
    throw new Error(`incomplete_arxiv_snapshot: ${papers.length} entries`)
  }

  const ordered = IDS.map(id => byId.get(id))
  const fetchedAt = new Date().toISOString()
  const outputs = [
    ['papers.json', { fetchedAt, papers: ordered.slice(0, 3) }],
    ['snapshot-after.json', { fetchedAt, papers: ordered }],
  ]
  const temporary = []
  try {
    for (const [name, snapshot] of outputs) {
      const path = `${demoDirectory}${name}`
      const temp = `${path}.${process.pid}.tmp`
      await writeFile(temp, `${JSON.stringify(snapshot, null, 2)}\n`, 'utf8')
      temporary.push([temp, path])
    }
    for (const [temp, path] of temporary) await rename(temp, path)
  } catch (error) {
    await Promise.all(temporary.map(([temp]) => rm(temp, { force: true })))
    throw error
  }
  console.log(`Fetched ${papers.length} papers from ${FETCH_URL}`)
  console.log(`Fetched at ${fetchedAt}; wrote papers.json (3) and snapshot-after.json (4)`)
}

main().catch(error => {
  console.error(`Sample fetch failed; existing snapshots were not replaced: ${error.message}`)
  process.exitCode = 1
})
