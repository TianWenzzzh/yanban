import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const out = resolve(root, 'artifacts/20261128T-writing-ui-negative')
mkdirSync(out, { recursive: true })

const files = {
  app: resolve(root, 'src/App.tsx'),
  exportMenu: resolve(root, 'src/components/ExportMenu.tsx'),
  css: resolve(root, 'src/globals.css'),
  writing: resolve(root, 'functions/core/writing.ts'),
}
const original = Object.fromEntries(Object.entries(files).map(([key, path]) => [key, readFileSync(path)]))

function build() {
  const result = spawnSync(process.execPath, ['scripts/build.mjs'], { cwd: root, encoding: 'utf8' })
  writeFileSync(resolve(out, 'build.log'), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  return result.status ?? 1
}

function runWriting(name) {
  const result = spawnSync(process.execPath, ['e2e/writing.mjs'], {
    cwd: root, encoding: 'utf8', env: { ...process.env, HEADED: '1', WRITING_EVIDENCE: name },
  })
  writeFileSync(resolve(out, `${name}.log`), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  writeFileSync(resolve(out, `${name}.rc`), `${result.status ?? 1}\n`)
  return result.status ?? 1
}

function runUnit(name) {
  const result = spawnSync(process.execPath, ['node_modules/vitest/vitest.mjs', 'run', 'tests/writing.test.ts'], { cwd: root, encoding: 'utf8' })
  writeFileSync(resolve(out, `${name}.log`), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  writeFileSync(resolve(out, `${name}.rc`), `${result.status ?? 1}\n`)
  return result.status ?? 1
}

function mutate(key, anchor, replacement) {
  const text = original[key].toString('utf8')
  const count = text.split(anchor).length - 1
  if (count !== 1) throw new Error(`${key} anchor occurs ${count} times, expected 1`)
  writeFileSync(files[key], text.replace(anchor, replacement))
}

function restore(key) {
  writeFileSync(files[key], original[key])
}

const records = []
try {
  const baselineBuild = build()
  const baselineRc = runWriting('2026-11-28-writing-ui-neg-baseline')
  records.push({ name: 'baseline', buildRc: baselineBuild, rc: baselineRc })
  if (baselineBuild !== 0 || baselineRc !== 0) throw new Error('baseline not green')

  mutate('app', `        <ToolDisclosure id="writing" title="写作导航" description="六步证据到写作 · 不调用模型" className="reveal">
          <WritingNavigator project={state.project} papers={shownPapers} matrix={displayMatrix ?? null} />
        </ToolDisclosure>
`, '')
  const navBuild = build()
  const navRc = runWriting('2026-11-28-writing-ui-neg-nav')
  restore('app')
  records.push({ name: 'remove-writing-card', buildRc: navBuild, rc: navRc, expected: 'navigator scenario fails' })

  mutate('exportMenu', `        <button type="button" onClick={() => { download(\`\${stem}-writing.md\`, projectToWritingMarkdown(project, papers, matrix), MARKDOWN_MIME); onExported?.('writing') }}>
          导出写作工作稿 Markdown
        </button>
        <button
          type="button"
          disabled={matrix === null}
          onClick={() => {
            if (matrix !== null) { download(\`\${stem}-evidence.tex\`, matrixToLatexEvidence(matrix, papers), 'text/plain;charset=utf-8'); onExported?.('writing') }
          }}
        >
          导出 LaTeX 摘要证据表
        </button>
`, '')
  const exportBuild = build()
  const exportRc = runWriting('2026-11-28-writing-ui-neg-export')
  restore('exportMenu')
  records.push({ name: 'remove-writing-downloads', buildRc: exportBuild, rc: exportRc, expected: 'export scenario fails' })

  mutate('css', '.writing__step--human .writing__step-status { color: var(--site-fg); }', '.writing__step--human .writing__step-status { color: var(--site-amber); }')
  const contrastBuild = build()
  const contrastRc = runWriting('2026-11-28-writing-ui-neg-contrast')
  restore('css')
  records.push({ name: 'restore-low-contrast-human-status', buildRc: contrastBuild, rc: contrastRc, expected: 'axe scenario fails' })

  mutate('writing', 'const quote = cell.value === UNKNOWN ? undefined : abstractQuote(paper.abstract, cell.evidence)', 'const quote = cell.value === UNKNOWN ? undefined : cell.evidence')
  const quoteRc = runUnit('2026-11-28-writing-ui-neg-quote')
  restore('writing')
  records.push({ name: 'bypass-abstract-quote-recovery', rc: quoteRc, expected: 'CRLF quote recovery unit test fails' })

  const restoredBuild = build()
  const restoredRc = runWriting('2026-11-28-writing-ui-neg-restored')
  const restoredExact = Object.entries(files).every(([key, path]) => readFileSync(path).equals(original[key]))
  records.push({ name: 'restored', buildRc: restoredBuild, rc: restoredRc, restoredExact })

  const valid = baselineRc === 0
    && records.filter(r => r.name !== 'baseline' && r.name !== 'restored').every(r => r.rc === 1)
    && restoredBuild === 0 && restoredRc === 0 && restoredExact
  writeFileSync(resolve(out, 'negative-control.json'), `${JSON.stringify({ valid, records }, null, 2)}\n`)
  process.exitCode = valid ? 0 : 1
} catch (error) {
  for (const key of Object.keys(files)) restore(key)
  writeFileSync(resolve(out, 'negative-control.json'), `${JSON.stringify({ valid: false, error: String(error), records }, null, 2)}\n`)
  process.exitCode = 1
}
