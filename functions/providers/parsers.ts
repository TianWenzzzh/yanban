import { paperKey, type Paper, type PaperSource } from '../core/paper.ts'

const MAX_TITLE = 1_000
const MAX_ABSTRACT = 12_000
const MAX_FIELD = 2_048
const MAX_RESULTS = 12

type ObjectValue = Record<string, unknown>

function object(value: unknown): ObjectValue {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('invalid_provider_response')
  return value as ObjectValue
}

function text(value: unknown, limit = MAX_FIELD): string {
  return typeof value === 'string' ? value.trim().slice(0, limit) : ''
}

function normalizedText(value: unknown, limit = MAX_FIELD): string {
  return text(value, limit).replace(/\s+/g, ' ').trim().slice(0, limit)
}

function decodeEntities(value: string): string {
  return value.replace(/&(?:#(\d+)|#x([\da-f]+)|amp|lt|gt|quot|apos|nbsp);/gi, (entity, decimal, hex) => {
    if (decimal) return String.fromCodePoint(Number(decimal))
    if (hex) return String.fromCodePoint(Number.parseInt(hex, 16))
    return {
      '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&apos;': "'", '&nbsp;': ' ',
    }[entity.toLowerCase()] ?? entity
  })
}

function cleanMarkup(value: unknown, limit: number): string {
  return normalizedText(decodeEntities(text(value, 100_000).replace(/<[^>]*>/g, ' ')), limit)
}

function year(value: unknown): number | null {
  const parsed = Number(value)
  return Number.isInteger(parsed) && parsed >= 1000 && parsed <= 9999 ? parsed : null
}

function citedBy(value: unknown): number | undefined {
  const parsed = Number(value)
  return Number.isInteger(parsed) && parsed >= 0 ? parsed : undefined
}

function makePaper(source: PaperSource, input: Omit<Paper, 'key' | 'source' | 'status' | 'exclusionReason'>): Paper {
  const paper: Paper = { ...input, key: '', source, status: 'unread', exclusionReason: '' }
  return { ...paper, key: paperKey(paper) }
}

function authorsFromCrossref(value: unknown): string[] {
  if (!Array.isArray(value)) return []
  return value.slice(0, 50).flatMap(item => {
    if (!item || typeof item !== 'object') return []
    const author = item as ObjectValue
    const name = normalizedText(`${text(author.given, 300)} ${text(author.family, 300)}`, 600)
      || normalizedText(author.name, 600)
    return name ? [name] : []
  })
}

export function parseCrossref(payload: unknown): Paper[] {
  const message = object(object(payload).message)
  if (!Array.isArray(message.items)) throw new Error('invalid_provider_response')
  return message.items.slice(0, MAX_RESULTS).flatMap(value => {
    if (!value || typeof value !== 'object') return []
    const item = value as ObjectValue
    const titleValue = Array.isArray(item.title) ? item.title[0] : item.title
    const title = cleanMarkup(titleValue, MAX_TITLE)
    if (!title) return []
    const doi = text(item.DOI, 500) || null
    const url = text(item.URL) || (doi ? `https://doi.org/${doi}` : '')
    const dateParts = item.issued && typeof item.issued === 'object'
      ? (item.issued as ObjectValue)['date-parts'] : null
    const issuedYear = Array.isArray(dateParts) && Array.isArray(dateParts[0]) ? dateParts[0][0] : null
    const updates = Array.isArray(item['update-to']) ? item['update-to'] as ObjectValue[] : []
    const retraction = updates.find(u => text(u?.type, 100).toLowerCase() === 'retraction')
    const containerTitle = Array.isArray(item['container-title']) ? text(item['container-title'][0], 500) : ''
    return [makePaper('crossref', {
      id: text(doi || url), title,
      abstract: cleanMarkup(item.abstract, MAX_ABSTRACT),
      authors: authorsFromCrossref(item.author), year: year(issuedYear), doi, url,
      citedBy: citedBy(item['is-referenced-by-count']),
      venue: containerTitle || null,
      publisher: normalizedText(item.publisher, 500) || null,
      type: text(item.type, 100) || null,
      ...(retraction ? { retracted: true, retractionNotice: text(retraction.DOI, 500) || null } : {}),
    })]
  })
}

export function openAlexAbstract(value: unknown): string {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return ''
  const words: string[] = []
  for (const [word, positions] of Object.entries(value as ObjectValue)) {
    if (!Array.isArray(positions)) continue
    for (const position of positions.slice(0, MAX_ABSTRACT)) {
      if (Number.isInteger(position) && Number(position) >= 0 && Number(position) < MAX_ABSTRACT) {
        words[Number(position)] = text(word, 500)
      }
    }
  }
  return normalizedText(words.join(' '), MAX_ABSTRACT)
}

export function parseOpenAlex(payload: unknown): Paper[] {
  const results = object(payload).results
  if (!Array.isArray(results)) throw new Error('invalid_provider_response')
  return results.slice(0, MAX_RESULTS).flatMap(value => {
    if (!value || typeof value !== 'object') return []
    const item = value as ObjectValue
    const title = normalizedText(item.title || item.display_name, MAX_TITLE)
    const id = text(item.id)
    if (!title || !id) return []
    const location = item.primary_location && typeof item.primary_location === 'object'
      ? item.primary_location as ObjectValue : {}
    const venueSource = location.source && typeof location.source === 'object'
      ? location.source as ObjectValue : {}
    const openAccess = item.open_access && typeof item.open_access === 'object'
      ? item.open_access as ObjectValue : {}
    const countsByYear = Array.isArray(item.counts_by_year)
      ? (item.counts_by_year as ObjectValue[]).slice(-5).flatMap(entry => {
        const y = year(entry?.year)
        const c = citedBy(entry?.cited_by_count)
        return y !== null && c !== undefined ? [{ year: y, count: c }] : []
      })
      : undefined
    const designs = Array.isArray(item.study_designs)
      ? (item.study_designs as unknown[]).flatMap(d => typeof d === 'string' && d ? [d] : [])
      : undefined
    const fwci = typeof item.fwci === 'number' && Number.isFinite(item.fwci) ? item.fwci : null
    // Live API returns an object {value, is_in_top_1_percent, is_in_top_10_percent}; older
    // payloads may carry a bare number. Accept both, range-check, else null (unknown).
    const percentileRaw = item.citation_normalized_percentile
    const percentileValue = typeof percentileRaw === 'number'
      ? percentileRaw
      : percentileRaw && typeof percentileRaw === 'object' && typeof (percentileRaw as ObjectValue).value === 'number'
        ? (percentileRaw as ObjectValue).value as number
        : null
    const percentile = percentileValue !== null && percentileValue >= 0 && percentileValue <= 1 ? percentileValue : null
    const authorships = Array.isArray(item.authorships) ? item.authorships : []
    const authors = authorships.slice(0, 50).flatMap(authorship => {
      if (!authorship || typeof authorship !== 'object') return []
      const author = (authorship as ObjectValue).author
      if (!author || typeof author !== 'object') return []
      const name = normalizedText((author as ObjectValue).display_name, 600)
      return name ? [name] : []
    })
    return [makePaper('openalex', {
      id, title, abstract: openAlexAbstract(item.abstract_inverted_index), authors,
      year: year(item.publication_year), doi: text(item.doi, 500) || null,
      url: text(location.landing_page_url) || id,
      retracted: item.is_retracted === true ? true : undefined,
      citedBy: citedBy(item.cited_by_count),
      venue: normalizedText(venueSource.display_name, 500) || null,
      issn: text(venueSource.issn_l, 20) || null,
      type: text(item.type, 100) || null,
      ...(typeof openAccess.is_oa === 'boolean' ? { oa: openAccess.is_oa } : {}),
      fwci, percentile,
      ...(countsByYear !== undefined ? { citesByYear: countsByYear } : {}),
      ...(designs !== undefined && designs.length > 0 ? { designs } : {}),
    })]
  })
}

function xmlTag(entry: string, name: string): string {
  const match = entry.match(new RegExp(`<(?:[\\w.-]+:)?${name}(?:\\s[^>]*)?>([\\s\\S]*?)<\\/(?:[\\w.-]+:)?${name}\\s*>`))
  return match ? decodeEntities(match[1]).trim() : ''
}

// Minimal balanced-tag check for the Atom shape arXiv returns: strip the XML declaration,
// comments and CDATA, then require every start tag to be closed by its matching end tag.
// Namespaced and self-closing tags are supported; this is deliberately not a full XML
// parser and never resolves external entities, so anything unrecognised fails closed.
function assertBalancedAtom(xml: string): void {
  const body = xml
    .replace(/<!--[\s\S]*?-->/g, ' ')
    .replace(/<!\[CDATA\[[\s\S]*?\]\]>/g, ' ')
    .replace(/<\?[\s\S]*?\?>/g, ' ')
  const tags = /<(\/?)([A-Za-z_][^\s<>]*)([^<>]*)>/g
  const open: string[] = []
  const rest = body.replace(tags, (_tag, closing: string, name: string, attributes: string) => {
    if (closing) {
      if (open.pop() !== name) throw new Error('invalid_arxiv_atom')
    } else if (!attributes.trimEnd().endsWith('/')) {
      open.push(name)
    }
    return ''
  })
  if (open.length || rest.includes('<')) throw new Error('invalid_arxiv_atom')
}

export function parseArxiv(xml: string): Paper[] {
  const feed = xml.match(/<feed(?:\s[^>]*)?>/)
  if (!feed || !/xmlns=(["'])http:\/\/www\.w3\.org\/2005\/Atom\1/.test(feed[0]) || !xml.includes('</feed>')) {
    throw new Error('invalid_arxiv_atom')
  }
  assertBalancedAtom(xml)
  const starts = xml.match(/<entry(?:\s[^>]*)?>/g) ?? []
  const entries = [...xml.matchAll(/<entry(?:\s[^>]*)?>([\s\S]*?)<\/entry>/g)]
  if (starts.length !== entries.length) throw new Error('invalid_arxiv_atom')
  return entries.slice(0, MAX_RESULTS).map(match => {
    const entry = match[1]
    const url = text(xmlTag(entry, 'id')).replace(/^http:/, 'https:')
    const trusted = /^https:\/\/arxiv\.org\/abs\/([A-Za-z0-9._/-]+)$/.exec(url)
    if (!trusted) throw new Error('invalid_arxiv_entry')
    const title = normalizedText(xmlTag(entry, 'title'), MAX_TITLE)
    if (!title) throw new Error('invalid_arxiv_entry')
    const authors = [...entry.matchAll(/<author(?:\s[^>]*)?>([\s\S]*?)<\/author>/g)]
      .slice(0, 50).map(author => normalizedText(xmlTag(author[1], 'name'), 600)).filter(Boolean)
    return makePaper('arxiv', {
      id: text(trusted[1].replace(/v\d+$/, ''), 500), title,
      abstract: normalizedText(xmlTag(entry, 'summary'), MAX_ABSTRACT), authors,
      year: year(xmlTag(entry, 'published').slice(0, 4)),
      doi: text(xmlTag(entry, 'doi'), 500) || null, url,
    })
  })
}
