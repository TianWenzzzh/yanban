import { createHash } from 'node:crypto'

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))

export async function waitUntilEnabled(locator, options = {}) {
  const timeoutMs = options.timeoutMs ?? 6_000
  const retryMs = options.retryMs ?? 60
  const deadline = Date.now() + timeoutMs
  for (;;) {
    if (await locator.isEnabled().catch(() => false)) return
    if (Date.now() >= deadline) throw new Error('control never became enabled')
    await sleep(retryMs)
  }
}

export async function pickComparePapers(matrix, wanted = 2, options = {}) {
  const timeoutMs = options.timeoutMs ?? 10_000
  const retryMs = options.retryMs ?? 60
  const boxes = matrix.getByRole('checkbox')
  const total = await boxes.count()
  let picked = 0
  for (let index = 0; index < total && picked < wanted; index += 1) {
    const box = boxes.nth(index)
    const deadline = Date.now() + timeoutMs
    for (;;) {
      if (await box.isChecked().catch(() => false)) {
        picked += 1
        break
      }
      let enabled
      try {
        enabled = await box.isEnabled()
      } catch {
        await sleep(retryMs)
        if (Date.now() >= deadline) throw new Error(`selected ${picked}/${wanted}: checkbox ${index + 1} disappeared`)
        continue
      }
      if (!enabled) break
      if (Date.now() >= deadline) throw new Error(`selected ${picked}/${wanted}: checkbox ${index + 1} never became checked`)
      await box.click({ timeout: 1_500 }).catch(() => undefined)
      await sleep(retryMs)
    }
  }
  if (picked < wanted) throw new Error(`selected ${picked}/${wanted}: not enough enabled papers with abstracts`)
  return picked
}

export async function readCompareSelectionDiagnostics(page) {
  return page.evaluate(() => {
    const boxes = [...document.querySelectorAll('.matrix__options input[type="checkbox"]')]
    const checkedKeys = boxes.filter(box => box.checked).map(box => box.id.replace(/^select-/, ''))
    let papers = []
    let storedProjectAvailable = false
    try {
      const projects = JSON.parse(localStorage.getItem('yanban.projects.v1') ?? '[]')
      if (Array.isArray(projects) && Array.isArray(projects[0]?.papers)) {
        papers = projects[0].papers
        storedProjectAvailable = true
      }
    } catch { /* diagnostics still report the DOM controls when storage is unreadable */ }
    const selected = papers.filter(paper => checkedKeys.includes(paper.key))
    const seenKeys = new Set()
    const seenIds = new Set()
    let eligibleSelectedCount = 0
    let selectedBlankAbstractCount = 0
    let selectedRetractedCount = 0
    for (const paper of selected) {
      const blank = typeof paper.abstract !== 'string' || paper.abstract.trim() === ''
      if (blank) selectedBlankAbstractCount += 1
      if (paper.retracted === true) selectedRetractedCount += 1
      if (blank || paper.retracted === true || seenKeys.has(paper.key) || seenIds.has(paper.id)) continue
      seenKeys.add(paper.key)
      seenIds.add(paper.id)
      eligibleSelectedCount += 1
    }
    const button = document.querySelector('.matrix__submit button')
    const status = document.querySelector('.matrix__submit [role="status"]')
    return {
      checkboxCount: boxes.length,
      enabledCheckboxCount: boxes.filter(box => !box.disabled).length,
      checkedCheckboxCount: boxes.filter(box => box.checked).length,
      storedProjectAvailable,
      selectedPaperCount: selected.length,
      eligibleSelectedCount,
      selectedBlankAbstractCount,
      selectedRetractedCount,
      selectedDuplicateKeyCount: selected.length - new Set(selected.map(paper => paper.key)).size,
      selectedDuplicateIdCount: selected.length - new Set(selected.map(paper => paper.id)).size,
      compareButtonDisabled: button === null ? null : button.disabled,
      matrixStatusState: status?.getAttribute('data-state') ?? null,
      matrixStatusText: (status?.textContent ?? '').trim().slice(0, 200),
    }
  })
}

export function releaseIdentityPassed(actual, expected) {
  return actual?.status === 'PASS'
    && expected?.status === 'PASS'
    && expected.allAssetsMatch === true
    && actual.expectedEntry === expected.entry
    && actual.expectedEntrySha256 === expected.entrySha256
    && actual.entry === expected.entry
    && actual.entrySha256 === expected.entrySha256
}

export async function verifyPublicReleaseIdentity(base, expected, fetchImpl = globalThis.fetch) {
  if (expected?.status !== 'PASS' || expected.allAssetsMatch !== true || !expected.entry || !expected.entrySha256) {
    throw new Error('release fingerprint is not a passing matching release')
  }
  const publicUrl = base.endsWith('/') ? base : `${base}/`
  const response = await fetchImpl(new URL(expected.entry, publicUrl))
  if (!response.ok) throw new Error(`entry HTTP ${response.status}`)
  const bytes = Buffer.from(await response.arrayBuffer())
  const observedSha256 = createHash('sha256').update(bytes).digest('hex')
  if (observedSha256 !== expected.entrySha256) {
    throw new Error(`entry SHA-256 mismatch: expected ${expected.entrySha256}, observed ${observedSha256}`)
  }
  return {
    status: 'PASS',
    publicUrl,
    entry: expected.entry,
    entrySha256: observedSha256,
    expectedEntry: expected.entry,
    expectedEntrySha256: expected.entrySha256,
    allAssetsMatch: expected.allAssetsMatch,
    bytes: bytes.length,
  }
}

export function rehearsalIterationPassed({ checks, restoredFromLocal }) {
  return Object.values(checks).every(Boolean) && restoredFromLocal === true
}

export function demoFlowPassed({ compareStatus, receipts, exportSaved, followUpStatus, releaseIdentity }) {
  return compareStatus === 200
    && Array.isArray(receipts)
    && receipts.some(text => text.includes('本次比较完成') && /填入\s*\d+\s*\/\s*\d+\s*格/.test(text))
    && exportSaved === true
    && typeof followUpStatus === 'string'
    && followUpStatus.includes('检查完成')
    && releaseIdentityPassed(releaseIdentity, releaseIdentity)
}

export async function captureCompareRound(page, matrix, round, options = {}) {
  const timeoutMs = options.timeoutMs ?? 90_000
  const startedAt = new Date().toISOString()
  const pending = page.waitForResponse(
    response => response.url().includes('/functions/v1/app/compare') && response.request().method() === 'POST',
    { timeout: timeoutMs },
  )
  pending.catch(() => {})
  const button = matrix.getByRole('button', { name: '开始比较', exact: true })
  await waitUntilEnabled(button, { timeoutMs })
  await button.click()
  const notice = matrix.getByRole('alertdialog')
  const firstEvent = await Promise.race([
    pending.then(() => 'response'),
    notice.waitFor({ state: 'visible', timeout: timeoutMs }).then(() => 'dialog'),
  ])
  if (firstEvent === 'dialog') await notice.getByRole('button', { name: '确认发送并比较' }).click()
  const response = await pending
  const status = response.status()
  const body = await response.json().catch(() => null)
  if (status !== 200) throw new Error(`compare response status ${status}`)
  if (!body?.requestId || !body?.matrix) throw new Error('compare response missing requestId or matrix')
  await matrix.getByRole('status').filter({ hasText: '本次比较完成' }).waitFor({ timeout: timeoutMs })
  const receipts = await matrix.getByRole('status').allInnerTexts()
  const finishedAt = new Date().toISOString()
  return { round, startedAt, finishedAt, status, requestId: body.requestId, matrix: body.matrix, receipts }
}
