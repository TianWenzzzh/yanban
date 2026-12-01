import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { assert, capture, isDirectRun, openLibraryDetails, waitForEntranceAnimations, withHarness, writeEvidence } from './harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const outputDir = resolve(root, 'artifacts', process.env.CSP_EVIDENCE || '2026-11-06-task-csp')

export async function run(browser, harness) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  const consoleMessages = []
  page.on('console', message => {
    if (message.type() === 'error') consoleMessages.push({ type: message.type(), text: message.text() })
  })
  page.on('pageerror', error => consoleMessages.push({ type: 'pageerror', text: String(error.message ?? error) }))
  await page.goto(harness.baseUrl)
  const policy = await page.locator('meta[http-equiv="Content-Security-Policy"]').getAttribute('content')
  assert(typeof policy === 'string', 'CSP meta policy is missing')
  const mounted = await page.locator('#root h1').count()
  const cspViolations = consoleMessages.filter(message => /content security policy|violat/i.test(message.text))
  assert(mounted > 0, `application root did not mount under CSP; violations=${JSON.stringify(cspViolations)}`)
  assert(cspViolations.length === 0, `browser reported CSP violations: ${JSON.stringify(cspViolations)}`)
  for (const directive of ["default-src 'self'", "script-src 'self'", "connect-src 'self' https://dashscope.aliyuncs.com https://api.deepseek.com https://api.openai.com", "object-src 'none'", "base-uri 'self'"]) {
    assert(policy.includes(directive), `CSP is missing required directive: ${directive}`)
  }
  assert(!/script-src[^;]*'unsafe-inline'/.test(policy), 'CSP permits inline scripts')
  // "Usable under CSP" has to be more than mounted: drive the zero-network sample and require
  // the library to render, otherwise this frame is byte-identical to the plain hero capture.
  await page.getByRole('button', { name: '打开示例课题', exact: true }).click()
  await openLibraryDetails(page)
  await page.locator('.paper__title a').first().waitFor({ timeout: 6_000 })
  const samplePapers = await page.locator('.paper__title a').count()
  assert(samplePapers > 0, `the sample workbench rendered no papers under CSP: ${samplePapers}`)
  const entrance = await waitForEntranceAnimations(page)
  await writeEvidence('browser-evidence.json', {
    suite: 'csp', policy, mounted, samplePapers, cspViolations, consoleMessages, entrance,
    scenarios: [{ name: 'restrictive CSP permits the real application shell', status: 'PASS', policy, mounted, samplePapers, cspViolations, consoleMessages, entrance }],
    failures: [],
  }, harness.evidenceDir)
  await capture(page, join(harness.evidenceDir, 'csp-shell.png'))
  console.log('[csp] 1/1 passed')
  await page.close()
}

if (isDirectRun(import.meta.url)) {
  await withHarness(run, { outputDir })
}
