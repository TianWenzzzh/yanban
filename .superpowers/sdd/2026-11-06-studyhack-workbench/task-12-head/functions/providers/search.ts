import { mergePapers, type Paper, type PaperSource } from '../core/paper.ts'
import { parseArxiv, parseCrossref, parseOpenAlex } from './parsers.ts'

export type SearchResult = { papers: Paper[]; failedSources: PaperSource[] }
export type SearchDeps = { fetch?: typeof fetch }

type SearchSource = Exclude<PaperSource, 'sample'>
type Provider = {
  source: SearchSource
  url(query: string): string
  parse(response: Response): Promise<Paper[]>
}

const providers: Provider[] = [
  {
    source: 'crossref',
    url(query) {
      const params = new URLSearchParams({ 'query.bibliographic': query, rows: '12' })
      return `https://api.crossref.org/works?${params}`
    },
    async parse(response) { return parseCrossref(await response.json()) },
  },
  {
    source: 'openalex',
    url(query) {
      const params = new URLSearchParams({ search: query, 'per-page': '12' })
      return `https://api.openalex.org/works?${params}`
    },
    async parse(response) { return parseOpenAlex(await response.json()) },
  },
  {
    source: 'arxiv',
    url(query) {
      const params = new URLSearchParams({ search_query: `all:${query}`, start: '0', max_results: '12' })
      return `https://export.arxiv.org/api/query?${params}`
    },
    async parse(response) { return parseArxiv(await response.text()) },
  },
]

export async function searchAll(query: string, deps: SearchDeps = {}): Promise<SearchResult> {
  const normalized = query.trim()
  if (!normalized || normalized.length > 120) throw new Error('invalid_input')
  const fetchImpl = deps.fetch ?? globalThis.fetch
  const overall = new AbortController()
  let timer: ReturnType<typeof setTimeout>
  const deadline = new Promise<never>((_resolve, reject) => {
    timer = setTimeout(() => { overall.abort(); reject(new Error('upstream_timeout')) }, 12_000)
  })
  const requests = providers.map(async provider => {
    const controller = new AbortController()
    const abort = () => controller.abort()
    const sourceTimer = setTimeout(abort, 8_000)
    overall.signal.addEventListener('abort', abort, { once: true })
    try {
      const response = await fetchImpl(provider.url(normalized), { signal: controller.signal })
      if (!response.ok) throw new Error(`upstream_http_${response.status}`)
      return (await provider.parse(response)).slice(0, 12)
    } finally {
      clearTimeout(sourceTimer)
      overall.signal.removeEventListener('abort', abort)
    }
  })
  try {
    // Each provider races the shared deadline individually, so a provider that already
    // fulfilled keeps its papers when the deadline fires; only pending ones settle failed.
    const settled = await Promise.allSettled(requests.map(request => Promise.race([request, deadline])))
    const failedSources: PaperSource[] = []
    const papers: Paper[] = []
    settled.forEach((result, index) => {
      if (result.status === 'fulfilled') papers.push(...result.value)
      else failedSources.push(providers[index].source)
    })
    return { papers: mergePapers(papers).slice(0, 12), failedSources }
  } finally {
    clearTimeout(timer!)
  }
}
