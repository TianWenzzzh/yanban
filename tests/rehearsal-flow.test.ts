import { afterEach, describe, expect, it, vi } from 'vitest'
import { readFileSync } from 'node:fs'
import * as flow from '../dev/rehearsal-flow.mjs'
import { pickComparePapers, waitUntilEnabled, type CheckboxLocator, type MatrixLocator } from '../dev/rehearsal-flow.mjs'

type CompareRoundCapture = (
  page: unknown,
  matrix: unknown,
  round: number,
  options?: { timeoutMs?: number },
) => Promise<{
  round: number
  startedAt: string
  finishedAt: string
  status: number
  requestId: string
  matrix: unknown
  receipts: string[]
}>
const captureCompareRound = (flow as unknown as { captureCompareRound: CompareRoundCapture }).captureCompareRound
const demoFlowPassed = (flow as unknown as {
  demoFlowPassed: (input: {
    compareStatus: number | null
    receipts: string[]
    exportSaved: boolean
    followUpStatus: string | null
    releaseIdentity?: unknown
  }) => boolean
}).demoFlowPassed
const releaseIdentityPassed = (flow as unknown as {
  releaseIdentityPassed: (actual: unknown, expected: unknown) => boolean
}).releaseIdentityPassed
const rehearsalIterationPassed = (flow as unknown as {
  rehearsalIterationPassed: (input: { checks: Record<string, boolean>; restoredFromLocal: boolean }) => boolean
}).rehearsalIterationPassed
const verifyPublicReleaseIdentity = (flow as unknown as {
  verifyPublicReleaseIdentity: (
    base: string,
    expected: { status: string; entry: string; entrySha256: string; allAssetsMatch?: boolean },
    fetchImpl?: typeof fetch,
  ) => Promise<unknown>
}).verifyPublicReleaseIdentity
const readCompareSelectionDiagnostics = (flow as unknown as {
  readCompareSelectionDiagnostics: (page: { evaluate: (callback: () => unknown) => Promise<unknown> }) => Promise<Record<string, unknown>>
}).readCompareSelectionDiagnostics

const releaseIdentity = {
  status: 'PASS',
  entry: '/assets/index-CG0R6vXA.js',
  entrySha256: '569be8cba39173571637dc9937fa1715ddcd0dde3de1990cce1d85c8a715c5ed',
  expectedEntry: '/assets/index-CG0R6vXA.js',
  expectedEntrySha256: '569be8cba39173571637dc9937fa1715ddcd0dde3de1990cce1d85c8a715c5ed',
  allAssetsMatch: true,
}

function checkbox(options: { disabled?: boolean; droppedClicks?: number; enableAfterChecks?: number } = {}) {
  let checked = false
  let clicks = 0
  let checks = 0
  const locator: CheckboxLocator = {
    async count() { return 1 },
    nth() { return locator },
    async isEnabled() {
      checks += 1
      return !options.disabled && (options.enableAfterChecks === undefined || checks > options.enableAfterChecks)
    },
    async isChecked() { return checked },
    async click() {
      clicks += 1
      if (clicks > (options.droppedClicks ?? 0)) checked = true
    },
  }
  return locator
}

function matrix(boxes: CheckboxLocator[]): MatrixLocator {
  const all: CheckboxLocator = {
    async count() { return boxes.length },
    nth(index: number) { return boxes[index] },
    async isEnabled() { return true },
    async isChecked() { return false },
    async click() { throw new Error('not used') },
  }
  return { getByRole: () => all }
}

const fast = { timeoutMs: 500, retryMs: 1 }

afterEach(() => vi.unstubAllGlobals())

describe('roadshow rehearsal selection diagnostics', () => {
  it('reports eligibility counts without titles, abstracts, queries or prompts', async () => {
    const boxes = [
      { id: 'select-key-1', checked: true, disabled: false },
      { id: 'select-key-2', checked: true, disabled: false },
      { id: 'select-key-3', checked: true, disabled: true },
    ]
    vi.stubGlobal('document', {
      querySelectorAll: (selector: string) => {
        if (selector === '.matrix__options input[type="checkbox"]') return boxes
        throw new Error(`unexpected selector: ${selector}`)
      },
      querySelector: (selector: string) => {
        if (selector === '.matrix__submit button') return { disabled: true }
        if (selector === '.matrix__submit [role="status"]') return { textContent: '选择 2–4 篇论文', getAttribute: () => 'idle' }
        throw new Error(`unexpected selector: ${selector}`)
      },
    })
    vi.stubGlobal('localStorage', {
      getItem: () => JSON.stringify([{ papers: [
        { key: 'key-1', id: 'W1', title: 'Private title one', abstract: 'Usable abstract' },
        { key: 'key-2', id: 'W2', title: 'Private title two', abstract: ' \n\t ' },
        { key: 'key-3', id: 'W3', title: 'Private title three', abstract: 'Usable abstract', retracted: true },
        { key: 'key-1', id: 'W1', title: 'Private duplicate', abstract: 'Usable abstract' },
      ] }]),
    })
    const page = { evaluate: async (callback: () => unknown) => callback() }
    const result = await readCompareSelectionDiagnostics(page)
    expect(result).toEqual({
      checkboxCount: 3,
      enabledCheckboxCount: 2,
      checkedCheckboxCount: 3,
      storedProjectAvailable: true,
      selectedPaperCount: 4,
      eligibleSelectedCount: 1,
      selectedBlankAbstractCount: 1,
      selectedRetractedCount: 1,
      selectedDuplicateKeyCount: 1,
      selectedDuplicateIdCount: 1,
      compareButtonDisabled: true,
      matrixStatusState: 'idle',
      matrixStatusText: '选择 2–4 篇论文',
    })
    const serialized = JSON.stringify(result)
    expect(serialized).not.toContain('Private')
    expect(serialized).not.toContain('Usable abstract')
  })

  it('keeps completed steps and structured selection diagnostics when F2 fails', () => {
    const source = readFileSync(new URL('../dev/rehearsal-timing.mjs', import.meta.url), 'utf8')
    const stepsIndex = source.indexOf('run.steps = steps')
    const tryIndex = source.indexOf('    try {', source.indexOf('const run ='))
    expect(stepsIndex).toBeGreaterThan(-1)
    expect(tryIndex).toBeGreaterThan(-1)
    expect(stepsIndex).toBeLessThan(tryIndex)
    expect(source).toContain('run.selectionDiagnostics = await readCompareSelectionDiagnostics(page)')
    expect(source).toContain('detail.selectionDiagnostics = await readCompareSelectionDiagnostics(page)')
  })
})

describe('roadshow rehearsal selection', () => {
  it('keeps retrying when Chromium drops clicks during checkbox replacement', async () => {
    await expect(pickComparePapers(matrix([checkbox({ droppedClicks: 4 }), checkbox()]), 2, fast)).resolves.toBe(2)
  })

  it('fails with the selection reading instead of waiting on a disabled compare button', async () => {
    await expect(pickComparePapers(matrix([checkbox({ disabled: true }), checkbox()]), 2, fast)).rejects.toThrow('selected 1/2')
  })

  it('waits for a compare button that becomes enabled after a re-render', async () => {
    await expect(waitUntilEnabled(checkbox({ enableAfterChecks: 3 }), fast)).resolves.toBeUndefined()
  })
})

function compareHarness(body: unknown, status = 200) {
  const response = { status: () => status, json: async () => body }
  const button = { isEnabled: async () => true, click: async () => undefined }
  const statusLocator = {
    filter: () => statusLocator,
    waitFor: async () => undefined,
    allInnerTexts: async () => ['本次比较完成：填入 3 / 8 格，未知 5 格'],
  }
  const notice = {
    count: async () => 0,
    waitFor: async () => { throw new Error('no confirmation dialog') },
    getByRole: () => { throw new Error('unexpected confirmation dialog') },
  }
  const matrix = {
    getByRole: (role: string) => role === 'button' ? button : role === 'alertdialog' ? notice : statusLocator,
  }
  const page = { waitForResponse: async () => response }
  return { page, matrix }
}

describe('roadshow revisit harness', () => {
  it('opens the collapsed tool cards before checking for new papers on the revisit page', () => {
    const source = readFileSync(new URL('../dev/rehearsal-timing.mjs', import.meta.url), 'utf8')
    const revisit = source.slice(source.indexOf("const f3 = await mark('F3_revisit'"), source.indexOf('const totals = {'))
    const openCards = revisit.indexOf('await openToolCards(page2)')
    const checkPapers = revisit.indexOf("getByRole('button', { name: '检查新文献' })")
    expect(openCards).toBeGreaterThan(-1)
    expect(checkPapers).toBeGreaterThan(openCards)
  })
})

describe('cloud fill-rate compare capture', () => {
  const body = {
    requestId: 'req-g1-r2',
    matrix: { columns: [], rows: [], filled: 3, total: 8, unknown: 5 },
  }

  it('does not mistake compare-service failure copy for a completed demo flow', () => {
    expect(demoFlowPassed({
      compareStatus: 503,
      receipts: ['比较服务暂不可用，请稍后再试。'],
      exportSaved: false,
      followUpStatus: null,
    })).toBe(false)
  })

  it('requires a real completion receipt, a saved export and a completed manual follow-up', () => {
    const completed = {
      compareStatus: 200,
      receipts: ['本次比较完成：填入 3 / 8 格，未知 5 格'],
      exportSaved: true,
      followUpStatus: '检查完成：没有新文献。',
    }
    expect(demoFlowPassed({ ...completed, releaseIdentity })).toBe(true)
    expect(demoFlowPassed({ ...completed, exportSaved: false, releaseIdentity })).toBe(false)
    expect(demoFlowPassed({ ...completed, followUpStatus: '检查失败', releaseIdentity })).toBe(false)
    expect(demoFlowPassed({ ...completed, receipts: [], releaseIdentity })).toBe(false)
  })

  it('requires the verified published entry identity before calling the demo flow complete', () => {
    const completed = {
      compareStatus: 200,
      receipts: ['本次比较完成：填入 3 / 8 格，未知 5 格'],
      exportSaved: true,
      followUpStatus: '检查完成：没有新文献。',
    }
    expect(demoFlowPassed(completed)).toBe(false)
    expect(demoFlowPassed({ ...completed, releaseIdentity })).toBe(true)
    expect(demoFlowPassed({
      ...completed,
      releaseIdentity: { ...releaseIdentity, entrySha256: '0'.repeat(64) },
    })).toBe(false)
  })

  it('requires local matrix restoration for every rehearsal iteration', () => {
    const checks = { C1: true, C2: true, C3: true, C5: true }
    expect(rehearsalIterationPassed({ checks, restoredFromLocal: false })).toBe(false)
    expect(rehearsalIterationPassed({ checks, restoredFromLocal: true })).toBe(true)
    expect(rehearsalIterationPassed({ checks: { ...checks, C5: false }, restoredFromLocal: true })).toBe(false)
  })

  it('verifies the live entry bytes against the published SHA-256', async () => {
    const bytes = new TextEncoder().encode('published entry bytes')
    const digest = await crypto.subtle.digest('SHA-256', bytes)
    const entrySha256 = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('')
    const expected = { status: 'PASS', entry: '/assets/index-live.js', entrySha256, allAssetsMatch: true }
    const fetchImpl: typeof fetch = async () => new Response(bytes, { status: 200 })
    await expect(verifyPublicReleaseIdentity('https://example.test/', expected, fetchImpl)).resolves.toMatchObject({
      status: 'PASS', entry: expected.entry, entrySha256,
    })
    await expect(verifyPublicReleaseIdentity('https://example.test/', {
      ...expected, entrySha256: '0'.repeat(64),
    }, fetchImpl)).rejects.toThrow('entry SHA-256 mismatch')
    await expect(verifyPublicReleaseIdentity('https://example.test/', expected, async () => new Response('', { status: 503 })))
      .rejects.toThrow('entry HTTP 503')
  })

  it('rejects a release identity that is not backed by a matching release fingerprint', () => {
    expect(releaseIdentityPassed(releaseIdentity, releaseIdentity)).toBe(true)
    expect(releaseIdentityPassed({ ...releaseIdentity, status: 'FAIL' }, releaseIdentity)).toBe(false)
    expect(releaseIdentityPassed({ ...releaseIdentity, entry: '/assets/index-other.js' }, releaseIdentity)).toBe(false)
    expect(releaseIdentityPassed(releaseIdentity, undefined)).toBe(false)
  })

  it('keeps the real requestId, matrix, receipts and round timestamps', async () => {
    const { page, matrix } = compareHarness(body)
    const result = await captureCompareRound(page, matrix, 1, { timeoutMs: 100 })
    expect(result).toMatchObject({
      round: 1,
      status: 200,
      requestId: 'req-g1-r2',
      matrix: body.matrix,
      receipts: ['本次比较完成：填入 3 / 8 格，未知 5 格'],
    })
    expect(Date.parse(result.finishedAt)).toBeGreaterThanOrEqual(Date.parse(result.startedAt))
  })

  it('waits for a delayed confirmation dialog before expecting the compare response', async () => {
    let dialogVisible = false
    let confirmed = false
    let sendResponse: (value: unknown) => void = () => { throw new Error('response not armed') }
    const pending = new Promise(resolve => { sendResponse = resolve })
    const response = { status: () => 200, json: async () => body }
    const button = {
      isEnabled: async () => true,
      click: async () => { dialogVisible = true },
    }
    const statusLocator = {
      filter: () => statusLocator,
      waitFor: async () => undefined,
      allInnerTexts: async () => ['本次比较完成：填入 3 / 8 格，未知 5 格'],
    }
    const notice = {
      count: async () => 0,
      waitFor: async () => {
        const deadline = Date.now() + 100
        while (!dialogVisible && Date.now() < deadline) await new Promise(resolve => setTimeout(resolve, 1))
        if (!dialogVisible) throw new Error('dialog stayed hidden')
      },
      getByRole: () => ({
        click: async () => { confirmed = true; sendResponse(response) },
      }),
    }
    const matrix = {
      getByRole: (role: string) => role === 'button' ? button : role === 'alertdialog' ? notice : statusLocator,
    }
    const page = { waitForResponse: async () => pending }
    const result = await captureCompareRound(page, matrix, 2, { timeoutMs: 200 })
    expect(confirmed).toBe(true)
    expect(result.requestId).toBe('req-g1-r2')
  })

  it('rejects a non-200 compare response instead of recording a successful round', async () => {
    const { page, matrix } = compareHarness({ error: 'upstream_rate_limited' }, 429)
    await expect(captureCompareRound(page, matrix, 1, { timeoutMs: 100 })).rejects.toThrow('compare response status 429')
  })
})
