import { describe, expect, it } from 'vitest'

import { projectToMarkdown } from '../functions/core/export'
import { createProject } from '../functions/core/project'

describe('export granularity declaration (v2 E7)', () => {
  it('states abstract-level verification granularity in the project markdown', () => {
    const project = createProject('tool use')
    const md = projectToMarkdown(project, [])
    expect(md).toContain('摘要级')
    expect(md).toContain('不承诺页码与全文')
  })
})