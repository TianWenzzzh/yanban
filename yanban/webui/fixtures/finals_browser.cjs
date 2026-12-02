const assert = require('node:assert/strict');
const { createServer } = require('node:http');
const fs = require('node:fs/promises');
const path = require('node:path');
const { once } = require('node:events');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright-core');

const dist = path.resolve(process.env.AIC_DIST || path.join(__dirname, '../dist'));
const out = process.env.AIC_SHOTS;
const modes = ['sample', 'research', 'reader', 'library', 'report', 'protocol', 'collaboration', 'defense'];
const selected = process.argv[2] ? modes.filter(mode => mode === process.argv[2]) : modes;
const mime = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css' };
const projectId = 'abcdef012345';
const alternateProjectId = 'fedcba654321';
const quote = 'A shared plan coordinates each agent.';
const paper = {
  id: 'p1', title: 'Shared planning in multi-agent systems', year: 2025, open_access: true, citation_count: 15,
  abstract: quote, url: 'https://example.org/paper', status: 'recommended',
};
const otherPaper = { ...paper, id: 'p2', title: 'Comparing scheduling among agents', abstract: 'Agents compare their schedules.', open_access: false, citation_count: 50 };
const unselectedPaper = { ...paper, id: 'p3', title: 'A baseline for distributed planning', citation_count: 0 };
const papers = [paper, otherPaper, unselectedPaper];
const intent = { topic: '多智能体任务分解', research_stage: 'unknown', confidence: 0.8, user_goal: '' };
const draft = '想了解多智能体如何分解任务';
const resolvedReply = '已找到相关论文 [1]。**可比较** <form><input name="external-field"></form>';
const taskId = 'orch-finals-fixture';
const collaboration = {
  task_id: taskId, status: 'completed', query: intent.topic, elapsed_ms: 350,
  plan: [
    { key: 'collect', partner: 'literature', input: '找论文' },
    { key: 'verify', partner: 'literature', input: '核对原文', depends: ['collect'] },
  ],
  subresults: [
    { stage_key: 'verify', partner: 'literature', source: 'static', state: 'TaskState.Failed', duration_ms: 20, rpc_calls: 1, error: 'private fixture details' },
    { stage_key: 'collect', partner: 'literature', source: 'discovery', state: 'TaskState.Completed', duration_ms: 200, rpc_calls: 2, error: '' },
  ],
  final_report: '## 协作记录\n\n核对环节暂未完成。',
  quality_gate: { enabled: false, rounds: [], final_verdict: '' }, error: '',
};
const readerFile = 'reader-demo.pdf';
const readerBlock = {
  id: 'abstract:0', section: 'abstract', sha: '1234567890abcdef',
  text: 'A shared plan coordinates each agent. The leader verifies the merged result.',
  sentences: ['A shared plan coordinates each agent.', 'The leader verifies the merged result.'],
};
const libraryBase = `/companion/library/${projectId}`;
const libraryPaper = {
  id: paper.id, project_id: projectId, title: paper.title, year: 2025, abstract: quote,
  authors: ['Ada', 'Grace'], doi: '10.1000/fixture',
  metrics: {
    citation_count: { value: 12, source: 'openalex', retrieved_at: '2026-11-28T00:00:00Z', status: 'ok' },
    journal_title: { value: 'Journal of Agent Systems', source: 'crossref', retrieved_at: '2026-11-28T00:00:00Z', status: 'ok' },
    impact_factor: { value: null, source: 'unavailable', retrieved_at: '2026-11-28T00:00:00Z', status: 'unknown' },
  },
  user_metrics: {},
  annotations: [{ id: 7, paper_id: paper.id, block_id: readerBlock.id, sentence_idx: 0,
    kind: 'method', note: 'Shared planning needs a verification step.', stale: false, created_at: '2026-11-28T00:00:00Z' }],
  translations: [],
};
const libraryTerms = [{ id: 1, term: 'multi-agent', translation: '多智能体', definition: 'Multiple agents coordinate.', source: 'user', paper_id: null }];
const importBytes = Buffer.from('PK\x03\x04fixture-library-zip');
const reportTitle = '综述：多智能体任务分解';
const originalMethod = '现有方法分别比较任务分解与结果验证。';
const previewMethod = '预览方法补充共享计划和独立验证，并明确两条路线的适用边界 [1]。';
const initialReportBody = `## 方法对比\n\n${originalMethod}\n\n## 下一步建议\n\n先核对实验设置。`;

async function assetsServer() {
  const server = createServer(async (req, res) => {
    const { pathname, searchParams } = new URL(req.url, 'http://localhost');
    if (pathname === `/companion/paper/${projectId}/export`) {
      const format = searchParams.get('format');
      const ids = searchParams.getAll('paper_ids');
      if (!['csv', 'ris', 'bib'].includes(format) || ids.length !== 2 || ids[0] !== otherPaper.id || ids[1] !== paper.id) {
        res.writeHead(422, { 'Content-Type': 'text/plain' }).end('Unexpected export selection');
        return;
      }
      res.writeHead(200, { 'Content-Type': 'application/octet-stream', 'Content-Disposition': `attachment; filename="papers.${format}"` });
      res.end(`${otherPaper.title}\n${paper.title}\n`);
      return;
    }
    const file = path.resolve(dist, '.' + (pathname === '/' ? '/index.html' : pathname));
    if (!file.startsWith(dist + path.sep)) { res.writeHead(404).end(); return; }
    try {
      const body = await fs.readFile(file);
      res.writeHead(200, { 'Content-Type': mime[path.extname(file)] || 'application/octet-stream' }).end(body);
    } catch (err) {
      res.writeHead(err.code === 'ENOENT' ? 404 : 500).end();
    }
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  return server;
}

async function screenshot(page, name, fullPage = false) {
  if (out) await page.screenshot({ path: path.join(out, name + '.png'), fullPage, animations: 'disabled' });
}

// 暗色主题走的是 CSS 变量色板，不是整页反相：html 上有 dark 类证明不了页面里没残留浅色画布。
// 按实际绘制点取背景色，任何一块亮底都算缺陷（slate 色族曾整族不进变量，离线示例页与协议页
// 在暗色下留了一整片 #f8fafc）。必须在被测页面上屏时调用，页面切走再测等于没测。
async function assertDarkCanvas(page, label) {
  const wasDark = await page.evaluate(() => document.documentElement.classList.contains('dark'));
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.waitForFunction(() => document.documentElement.classList.contains('dark'));
  const canvas = await page.evaluate(() => {
    const at = (x, y) => {
      for (let node = document.elementFromPoint(x, y); node; node = node.parentElement) {
        const bg = getComputedStyle(node).backgroundColor;
        if (bg && bg !== 'rgba(0, 0, 0, 0)') {
          const [r, g, b] = bg.match(/\d+/g).map(Number);
          return { bg, lum: (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255, cls: String(node.className).slice(0, 70) };
        }
      }
      return null;
    };
    return { topRight: at(innerWidth - 8, 8), midRight: at(innerWidth - 8, Math.floor(innerHeight * 0.5)),
             bottom: at(Math.floor(innerWidth * 0.5), innerHeight - 8) };
  });
  const light = Object.entries(canvas).filter(([, v]) => !v || v.lum >= 0.2);
  assert.deepEqual(light, [], `${label}: dark mode left a light canvas ${JSON.stringify(canvas)}`);
  await page.emulateMedia({ colorScheme: wasDark ? 'dark' : 'light' });
}

async function downloadText(page, button, extension = '.md') {
  const pending = page.waitForEvent('download');
  await page.getByRole('button', { name: button, exact: true }).click();
  const file = await pending;
  assert.ok(file.suggestedFilename().endsWith(extension));
  return fs.readFile(await file.path(), 'utf8');
}

async function run(browser, origin, mode) {
  const widths = [1366, 390];
  for (const width of widths) {
    const height = width === 390 ? 844 : 900;
    const context = await browser.newContext({ viewport: { width, height }, locale: 'zh-CN' });
    const requests = [];
    const unexpected = [];
    const errors = [];
    let turns = 0;
    let citeCalls = 0;
    let readerAnnotations = [];
    let reportBody = initialReportBody;
    let reportHistory = [];
    let reportSequence = 0;
    let delayNextSuggestionGet = false;
    let releaseSuggestionGet;
    let suggestionGetStarted;
    let delayedSuggestionSnapshot;
    let delayNextSuggestionReview = false;
    let releaseSuggestionReview;
    let suggestionReviewStarted;
    let delayedSuggestionReviewSnapshot;
    let delayNextSection = false;
    let releaseSection;
    let sectionStarted;
    let failNextSuggestionGet = false;
    let delayNextBrief = false;
    let releaseBrief;
    let briefStarted;
    let delayNextReportExport = false;
    let releaseReportExport;
    let reportExportStarted;
    let delayNextHealth = false;
    let releaseHealth;
    let healthStarted;
    let currentDemoId = '';
    let traceWindows = [];
    let defenseFingerprint;
    const reportPayload = () => ({ title: reportTitle, body: reportBody, words: reportBody.length,
      papers: null, used_matrix: null, removed_titles: null, restored: true });
    const reportLedgerPayload = () => ({ ledger: reportHistory.length ? {
      version: 1, history: reportHistory, content: reportBody,
    } : null, body: reportBody });
    const reportSuggestion = id => {
      const create = reportHistory.find(event => event.type === 'create' && event.suggestion_id === id);
      const reviews = reportHistory.filter(event => event.suggestion_id === id && event.type !== 'create');
      return { create, reviews };
    };
    let activeLibraryTerms = libraryTerms.map(row => ({ ...row }));
    await context.route('**/*', async route => {
      const request = route.request();
      const url = new URL(request.url());
      if (url.origin === origin && (url.pathname === '/' || url.pathname.startsWith('/assets/'))) return route.continue();
      requests.push(`${request.method()} ${url.pathname}`);
      if (url.origin !== origin) { unexpected.push(url.origin); return route.abort(); }
      if (url.pathname === '/companion/chat/steps') return route.fulfill({ json: { steps: [] } });
      const readerPath = `/companion/paper/${projectId}/${readerFile}`;
      if (url.pathname === `${readerPath}/blocks`) return route.fulfill({ json: { blocks: [readerBlock] } });
      if (url.pathname === `${readerPath}/annotations` && request.method() === 'GET') {
        return route.fulfill({ json: { annotations: readerAnnotations } });
      }
      if (url.pathname === `${readerPath}/annotations` && request.method() === 'POST') {
        const body = request.postDataJSON();
        assert.equal(body.block_id, readerBlock.id);
        assert.equal(body.anchor_sha, readerBlock.sha);
        const annotation = { id: readerAnnotations.length + 1, ...body, stale: false, created_at: '2026-11-28T00:00:00Z' };
        readerAnnotations.push(annotation);
        return route.fulfill({ json: annotation });
      }
      const annotationDelete = new RegExp(`^${readerPath}/annotations/(\\d+)$`).exec(url.pathname);
      if (annotationDelete && request.method() === 'DELETE') {
        readerAnnotations = readerAnnotations.filter(row => row.id !== Number(annotationDelete[1]));
        return route.fulfill({ json: { deleted: Number(annotationDelete[1]) } });
      }
      if (url.pathname === `${readerPath}/translate-block` && request.method() === 'POST') {
        assert.equal(request.postDataJSON().block_id, readerBlock.id);
        return route.fulfill({ json: { sentences: readerBlock.sentences.map((text, idx) => ({
          idx, text, translation: `共享计划协调每个智能体。${idx + 1}`, cached: true,
        })) } });
      }
      if (url.pathname === '/companion/paper/fetch-pdf' && request.method() === 'POST') {
        assert.equal(request.postDataJSON().project_id, projectId);
        assert.equal(request.postDataJSON().paper.id, paper.id);
        return route.fulfill({ json: { pdf_url: `/companion/papers/pdf/${projectId}/${readerFile}`, state: 'READ' } });
      }
      if (mode === 'report') {
        const root = `/companion/report/${projectId}`;
        if (url.pathname === '/companion/chat/stream') {
          const requestedProject = request.postDataJSON().project_id;
          const nextProject = requestedProject === projectId ? alternateProjectId : projectId;
          const snapshot = { project_id: nextProject, intent, state: 'DELIVER',
            papers: requestedProject === projectId ? [] : papers, search_ran: true };
          return route.fulfill({ contentType: 'text/event-stream', body: [
            ['meta', snapshot], ['delta', { text: '已切换到另一项研究。' }], ['done', snapshot],
          ].map(([event, data]) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`).join('') });
        }
        if (url.pathname === `/companion/project/${projectId}`) return route.fulfill({ json: {
          project_id: projectId, intent, state: 'DELIVER', papers,
          messages: [{ role: 'user', content: draft }, { role: 'assistant', content: '综述已保存。' }],
        } });
        if (url.pathname === `/companion/paper/${projectId}`) return route.fulfill({ json: { papers } });
        if (url.pathname === `/companion/paper/${alternateProjectId}`) return route.fulfill({ json: { papers: [] } });
        if (url.pathname === `/companion/intent/plan/${projectId}` || url.pathname === `/companion/intent/plan/${alternateProjectId}`) return route.fulfill({ json: { stored: true } });
        if (url.pathname === `${root}/latest`) return route.fulfill({ json: reportPayload() });
        if (url.pathname === `${root}/brief` && request.method() === 'GET') {
          return route.fulfill({ json: { questions: [{ key: 'scope', text: '摘要范围？',
            options: [{ value: 'focused', label: '聚焦本题', effect: '只保留与本题直接相关的方法。' }] }],
            answers: {}, answered: false, skipped: false, recorded: false } });
        }
        if (url.pathname === `${root}/brief` && request.method() === 'POST') {
          assert.deepEqual(request.postDataJSON(), { skip: true });
          if (delayNextBrief) {
            delayNextBrief = false;
            briefStarted();
            await new Promise(resolve => { releaseBrief = resolve; });
          }
          return route.fulfill({ json: { questions: [], answers: {}, answered: false, skipped: true, recorded: true } });
        }
        if (url.pathname === `${root}/stream` && request.method() === 'POST') {
          const payload = { ...reportPayload(), ok: true, state: 'DELIVER', degraded: false };
          return route.fulfill({ contentType: 'text/event-stream', body: `event: done\ndata: ${JSON.stringify(payload)}\n\n` });
        }
        if (url.pathname === `${root}/section` && request.method() === 'POST') {
          const body = request.postDataJSON();
          assert.equal(body.title, reportTitle);
          assert.equal(body.section, '方法对比');
          assert.equal(body.persist, false);
          assert.equal(body.instruction, '补充验证边界');
          const previewBody = reportBody.replace(originalMethod, previewMethod);
          assert.notEqual(previewBody, reportBody);
          if (delayNextSection) {
            delayNextSection = false;
            sectionStarted();
            await new Promise(resolve => { releaseSection = resolve; });
          }
          return route.fulfill({ json: { ok: true, title: reportTitle, section: body.section,
            text: previewMethod, body: previewBody, words: previewBody.length, removed_titles: [], degraded: false } });
        }
        if (url.pathname === `${root}/suggestions` && request.method() === 'GET') {
          assert.equal(url.searchParams.get('title'), reportTitle);
          const snapshot = structuredClone(reportLedgerPayload());
          if (delayNextSuggestionGet) {
            delayNextSuggestionGet = false;
            const shouldFail = failNextSuggestionGet;
            failNextSuggestionGet = false;
            delayedSuggestionSnapshot = snapshot;
            suggestionGetStarted();
            await new Promise(resolve => { releaseSuggestionGet = resolve; });
            return route.fulfill(shouldFail
              ? { status: 500, json: { detail: '建议历史暂时不可用' } }
              : { json: snapshot });
          }
          return route.fulfill({ json: snapshot });
        }
        if (url.pathname === `${root}/suggestions` && request.method() === 'POST') {
          const body = request.postDataJSON();
          assert.equal(url.searchParams.get('title'), reportTitle);
          assert.equal(body.before, reportBody);
          assert.equal(body.target, '方法对比');
          assert.ok(body.after.includes(previewMethod));
          assert.equal(reportHistory.some(event => event.suggestion_id === body.suggestion_id), false);
          const event = { seq: ++reportSequence, type: 'create', ...body };
          reportHistory.push(event);
          return route.fulfill({ json: reportLedgerPayload() });
        }
        const review = new RegExp(`^${root}/suggestions/([^/]+)/review$`).exec(url.pathname);
        if (review && request.method() === 'POST') {
          const id = decodeURIComponent(review[1]);
          const body = request.postDataJSON();
          const suggestion = reportSuggestion(id);
          assert.ok(suggestion.create);
          assert.equal(suggestion.reviews.length, 0);
          assert.ok(['accept', 'reject'].includes(body.decision));
          if (body.decision === 'accept') reportBody = suggestion.create.after;
          reportHistory.push({ seq: ++reportSequence, type: 'review', suggestion_id: id, ...body });
          const snapshot = structuredClone(reportLedgerPayload());
          if (delayNextSuggestionReview) {
            delayNextSuggestionReview = false;
            delayedSuggestionReviewSnapshot = snapshot;
            suggestionReviewStarted();
            await new Promise(resolve => { releaseSuggestionReview = resolve; });
            return route.fulfill({ json: snapshot });
          }
          return route.fulfill({ json: reportLedgerPayload() });
        }
        const rollback = new RegExp(`^${root}/suggestions/([^/]+)/rollback$`).exec(url.pathname);
        if (rollback && request.method() === 'POST') {
          const id = decodeURIComponent(rollback[1]);
          const suggestion = reportSuggestion(id);
          assert.equal(suggestion.reviews[0]?.decision, 'accept');
          reportBody = suggestion.create.before;
          reportHistory.push({ seq: ++reportSequence, type: 'rollback', suggestion_id: id,
            actor: request.postDataJSON().actor || '' });
          return route.fulfill({ json: reportLedgerPayload() });
        }
        if (url.pathname === `/companion/exports/${projectId}/report`) {
          assert.equal(url.searchParams.get('title'), reportTitle);
          if (delayNextReportExport) {
            delayNextReportExport = false;
            reportExportStarted();
            await new Promise(resolve => { releaseReportExport = resolve; });
          }
          return route.fulfill({ contentType: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            headers: { 'Content-Disposition': `attachment; filename="${reportTitle}.docx"` }, body: 'fixture-docx' });
        }
        if (url.pathname === `/companion/exports/${projectId}/latex`) {
          assert.equal(url.searchParams.get('title'), reportTitle);
          assert.equal(url.searchParams.get('template'), 'ieee');
          return route.fulfill({ contentType: 'application/zip',
            headers: { 'Content-Disposition': `attachment; filename="${reportTitle}.latex.zip"` }, body: 'fixture-latex-zip' });
        }
        if (url.pathname === `${root}/lint`) {
          assert.equal(url.searchParams.get('title'), reportTitle);
          return route.fulfill({ json: { title: reportTitle, sections: ['结论'], citations: [], unknown_citations: [],
            issues: [{ code: 'missing_section', severity: 'warning', message: '缺少「摘要」节', evidence: '摘要' }],
            summary: { section_count: 1, citation_count: 0, error_count: 0, warning_count: 6, info_count: 1 } } });
        }
      }
      if (mode === 'library') {
        const writingGuideMatch = /^\/companion\/writing\/([^/]+)\/guide$/.exec(url.pathname);
        if (writingGuideMatch) {
          return route.fulfill({ json: {
            counts: { papers: 2, abstracts: 2, compared: 2, verified: 3, unknown: 1 },
            steps: [
              { id: 'scope', title: '定问题', status: 'ready', detail: '已记录检索主题；请人工补全研究对象、时间范围与比较边界。' },
              { id: 'sources', title: '圈范围', status: 'ready', detail: '当前有 2 篇含摘要文献；排除理由应保留。' },
              { id: 'compare', title: '建证据表', status: 'ready', detail: '已核验 3 格，未知 1 格。' },
              { id: 'limits', title: '写局限', status: 'next', detail: '添加“局限”列并核对摘要；没有支撑就保留未知。' },
              { id: 'citations', title: '核对引用', status: 'ready', detail: '比较文献均有 DOI 或链接；正文引用仍需人工核对。' },
              { id: 'write', title: '人工成文', status: 'human', detail: '研伴只提供证据与结构，不自动生成综述正文或结论。' },
            ],
          } });
        }
        if (url.pathname === `/companion/exports/${projectId}/writing`) {
          const format = url.searchParams.get('format');
          assert.ok(['markdown', 'latex'].includes(format));
          return route.fulfill({
            contentType: format === 'latex' ? 'application/x-tex' : 'text/markdown; charset=utf-8',
            headers: { 'Content-Disposition': `attachment; filename="yanban-${format === 'latex' ? 'evidence' : 'writing'}-${projectId}.${format === 'latex' ? 'tex' : 'md'}"` },
            body: format === 'latex' ? '\\documentclass{ctexart}\n\\end{document}\n' : '# 写作工作稿\n人工成文\n',
          });
        }
      }
      if (mode === 'library' && url.pathname.startsWith('/companion/library/')) {
        const parts = url.pathname.split('/');
        const targetProject = decodeURIComponent(parts[3] || '');
        const root = `/companion/library/${targetProject}`;
        if (url.pathname === `${root}/terms` && request.method() === 'GET') {
          return route.fulfill({ json: { terms: targetProject === projectId ? activeLibraryTerms : [] } });
        }
        if (url.pathname === `${root}/terms` && request.method() === 'POST') {
          assert.equal(targetProject, projectId);
          const body = request.postDataJSON();
          assert.equal(body.term, 'planner');
          assert.equal(body.translation, '规划器');
          const term = { id: activeLibraryTerms.length + 1, ...body, definition: '', paper_id: null, source: 'user' };
          activeLibraryTerms.push(term);
          return route.fulfill({ json: term });
        }
        if (url.pathname === `${root}/search`) {
          assert.equal(targetProject, projectId);
          assert.equal(url.searchParams.get('limit'), '10');
          const query = url.searchParams.get('query');
          if (query === '服务故障') return route.fulfill({ status: 503, json: { detail: '检索服务暂不可用' } });
          assert.equal(query, 'plan');
          return route.fulfill({ json: { results: [
            { paper_id: paper.id, evidence_type: 'paper', field: 'title', title: paper.title, evidence: paper.title },
            { paper_id: paper.id, evidence_type: 'annotation', annotation_id: 7, evidence: libraryPaper.annotations[0].note },
            { paper_id: paper.id, evidence_type: 'term', term: activeLibraryTerms[0], evidence: 'Multiple agents coordinate.' },
          ] } });
        }
        if (url.pathname === `${root}/fulltext`) {
          assert.equal(targetProject, projectId);
          assert.equal(url.searchParams.get('query'), 'plan');
          assert.equal(url.searchParams.get('limit'), '10');
          return route.fulfill({ json: { results: [{ paper_id: paper.id, title: paper.title,
            snippet: 'A shared plan coordinates each agent.', page: 2, section: 'abstract', evidence_type: 'fulltext' }] } });
        }
        if (url.pathname === `${root}/paper/${paper.id}` && request.method() === 'GET') {
          return route.fulfill({ json: libraryPaper });
        }
        if (url.pathname === `${root}/annotations`) {
          assert.equal(targetProject, projectId);
          assert.equal(url.searchParams.get('paper_id'), paper.id);
          return route.fulfill({ json: { annotations: libraryPaper.annotations } });
        }
        if (url.pathname === `${root}/paper/${paper.id}/metadata` && request.method() === 'POST') {
          assert.deepEqual(request.postDataJSON(), { user_metrics: { journal_title: 'User supplied journal' } });
          const updated = { ...libraryPaper, user_metrics: { journal_title: 'User supplied journal' }, metrics: {
            ...libraryPaper.metrics,
            journal_title: { value: 'User supplied journal', source: 'user', retrieved_at: '2026-11-28T00:00:00Z', status: 'ok', authority: 'non_authoritative' },
          } };
          return route.fulfill({ json: { paper: updated } });
        }
        if (url.pathname === `${root}/paper/${paper.id}/classify` && request.method() === 'POST') {
          assert.deepEqual(request.postDataJSON(), { use_llm: false });
          return route.fulfill({ json: { classification: { discipline: '人工智能', confidence: 0.91, method: 'offline_keywords', use_llm: false } } });
        }
        if (url.pathname === `${root}/duplicates`) {
          assert.equal(targetProject, projectId);
          assert.equal(url.searchParams.get('threshold'), '0.9');
          await new Promise(resolve => setTimeout(resolve, 250));
          return route.fulfill({ json: { pairs: [{ a_paper_id: paper.id, b_paper_id: otherPaper.id, score: 0.94, basis: 'fulltext' }] } });
        }
        if (url.pathname === `${root}/export`) {
          assert.equal(targetProject, projectId);
          return route.fulfill({ contentType: 'application/zip', headers: { 'Content-Disposition': `attachment; filename="library-${projectId}.zip"` }, body: importBytes });
        }
        if (url.pathname === `${root}/import` && request.method() === 'POST') {
          assert.equal(targetProject, projectId);
          assert.deepEqual(request.postDataBuffer(), importBytes);
          return route.fulfill({ json: { summary: { papers: 2, annotations: 1, terms: 1, pdfs: 1 } } });
        }
      }
      if (mode === 'collaboration') {
        if (url.pathname === '/task' && request.method() === 'POST') {
          assert.equal(request.postDataJSON().query, intent.topic);
          return route.fulfill({ json: { task_id: taskId } });
        }
        if (url.pathname === `/task/${taskId}`) return route.fulfill({ json: collaboration });
      }
      if (mode === 'research' || mode === 'collaboration') {
        if (url.pathname === '/companion/chat/stream') {
          turns += 1;
          const body = request.postDataJSON();
          assert.equal(body.project_id, turns === 1 ? null : projectId);
          const snap = { project_id: projectId, intent, state: 'SCREEN', papers, search_ran: true };
          const events = turns === 1 ? [['meta', snap], ['delta', { text: resolvedReply }], ['done', snap]]
            : [['meta', snap], ['delta', { text: '本轮只完成了草稿。' }]];
          return route.fulfill({ contentType: 'text/event-stream', body: events.map(([event, data]) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`).join('') });
        }
        if (url.pathname === `/companion/project/${projectId}`) return route.fulfill({ json: {
          project_id: projectId, intent, state: 'SCREEN', papers,
          messages: [{ role: 'user', content: draft }, { role: 'assistant', content: '已找到相关论文 [1]。**可比较**' }],
        } });
        if (url.pathname === `/companion/report/${projectId}/latest`) return route.fulfill({ status: 404, body: 'missing' });
        if (url.pathname === `/companion/paper/${projectId}`) return route.fulfill({ json: { papers: [] } });
        if (url.pathname === `/companion/paper/${projectId}/export`) return route.continue();
        if (url.pathname === '/companion/paper/feedback') return route.fulfill({ status: 503, body: 'unavailable' });
        if (url.pathname === `/companion/intent/plan/${projectId}`) return route.fulfill({ json: { stored: true } });
        if (url.pathname === '/companion/cite/context') {
          assert.equal(request.postDataJSON().paper_id, paper.id);
          citeCalls += 1;
          if (citeCalls === 1) return route.fulfill({ json: { status: 'grounded', spans: [{ text: quote, source: '摘要' }] } });
          return route.fulfill({ json: { status: 'misnumbered', spans: [], supporter: {
            idx: 1, paper_id: otherPaper.id, title: otherPaper.title, text: otherPaper.abstract, source: '摘要', stance: 'support',
          } } });
        }
        if (url.pathname === `/companion/literature/${projectId}/matrix`) {
          assert.deepEqual(request.postDataJSON().paper_ids, [paper.id, otherPaper.id]);
          return route.fulfill({ json: {
            columns: [['method', '方法'], ['metric', '指标']], rows: [{ id: 'p1', title: paper.title, year: paper.year,
              cells: { method: '共享计划', metric: '无来源数字' }, evidence: { method: quote },
              evidence_sources: { method: '摘要' } }, { id: 'p2', title: otherPaper.title, year: otherPaper.year,
              cells: { method: '比较调度', metric: '未知' }, evidence: { method: otherPaper.abstract },
              evidence_sources: { method: '摘要' } }], cached: false, fulltext_rows: 0,
          } });
        }
      }
      if (mode === 'defense') {
        if (url.pathname === '/health') {
          if (delayNextHealth) {
            delayNextHealth = false;
            healthStarted();
            await new Promise(resolve => { releaseHealth = resolve; });
          }
          return route.fulfill({ json: { status: 'ok', leader_aic: 'yanban-leader' } });
        }
        if (url.pathname === '/companion/defense/manifest') {
          assert.equal(url.searchParams.get('project_id'), projectId);
          return route.fulfill({ json: {
            schema_version: 1, captured_at: '2026-11-28T00:00:00Z',
            entry: { path: '/', status: 'captured', sha256: 'a'.repeat(64), bytes: 412 },
            bundle: { status: 'captured', sha256: 'b'.repeat(64), asset_count: 2, total_bytes: 900 },
            assets: [
              { path: '/assets/index-fixture.js', sha256: 'c'.repeat(64), bytes: 500 },
              { path: '/assets/index-fixture.css', sha256: 'd'.repeat(64), bytes: 400 },
            ],
            deployment: { status: 'unknown', sha256: null, reason: '未注入 AIC_DEPLOYMENT_SHA' },
            library_package: { status: 'captured', project_id: projectId, sha256: 'e'.repeat(64),
              bytes: 789, exported_at: '2026-11-28T00:00:00Z' },
          } });
        }
      }
      if (mode === 'protocol') {
        if (url.pathname === '/amp/latest') return route.fulfill({ status: 503, body: 'unavailable' });
        if (url.pathname === '/protocol/aip' || url.pathname === '/protocol/a2a') {
          const suppliedId = url.searchParams.get('ui_task_id') || '';
          assert.match(suppliedId, /^ui-protocol-/u);
          if (currentDemoId) assert.equal(suppliedId, currentDemoId);
          else currentDemoId = suppliedId;
        }
        if (url.pathname === '/protocol/aip') return route.fulfill({ json: {
          face: 'AIP', round_trips: 1, elapsed_ms: 12, result_text: '', endpoint: 'http://127.0.0.1:8021/rpc',
          session_id: 's-aip-fixture', task_id: 't-aip-fixture', error: 'fixture unavailable',
        } });
        if (url.pathname === '/protocol/a2a') return route.fulfill({ json: {
          face: 'A2A', round_trips: 2, elapsed_ms: 15, result_text: '独立的对照结果', endpoint: 'https://partners.example.org/',
          rpc_id: 'rpc-a2a-fixture', session_id: 's-a2a-fixture', task_id: 't-a2a-fixture', error: '',
        } });
        if (url.pathname === '/companion/interop/traces') {
          traceWindows.push({ start_at: url.searchParams.get('start_at'), end_at: url.searchParams.get('end_at') });
          const requestedId = url.searchParams.get('ui_task_id') || '';
          if (requestedId !== currentDemoId) return route.fulfill({ json: {
            schema_version: 2, capture_status: 'NOT_CAPTURED', record_count: 0, records: [], summary: [], truncated: false,
          } });
          const base = { ui_task_id: currentDemoId, system_key: 'mcp_gateway', parent_trace_id: null,
            amp_session_id: null, amp_task_id: null, aip_session_id: null, aip_task_id: null,
            a2a_session_id: null, a2a_task_id: null, rpc_id: null, wutong_task_id: null };
          const records = [
            { ...base, trace_id: 'tr-aip-start', occurred_at: '2026-11-28T00:00:00Z', stage_key: 'protocol_aip',
              event_type: 'start', status: 'started', evidence_kind: 'loopback', aip_session_id: 's-aip-fixture', aip_task_id: 't-aip-fixture' },
            { ...base, trace_id: 'tr-aip-finish', occurred_at: '2026-11-28T00:00:01Z', stage_key: 'protocol_aip',
              event_type: 'finish', status: 'failed', evidence_kind: 'loopback', parent_trace_id: 'tr-aip-start', aip_session_id: 's-aip-fixture', aip_task_id: 't-aip-fixture' },
            { ...base, trace_id: 'tr-a2a-start', occurred_at: '2026-11-28T00:00:00Z', stage_key: 'protocol_a2a',
              event_type: 'start', status: 'started', evidence_kind: 'real', a2a_session_id: 's-a2a-fixture', a2a_task_id: 't-a2a-fixture', rpc_id: 'rpc-a2a-fixture' },
            { ...base, trace_id: 'tr-a2a-finish', occurred_at: '2026-11-28T00:00:01Z', stage_key: 'protocol_a2a',
              event_type: 'finish', status: 'succeeded', evidence_kind: 'real', parent_trace_id: 'tr-a2a-start', a2a_session_id: 's-a2a-fixture', a2a_task_id: 't-a2a-fixture', rpc_id: 'rpc-a2a-fixture' },
          ];
          const summary = ['protocol_aip', 'protocol_a2a'].map(stage_key => {
            const rows = records.filter(row => row.stage_key === stage_key);
            return { stage_key, outcome: rows[1].status, incomplete: false, incomplete_reasons: [],
              task_ids: Object.fromEntries(['amp_session_id', 'amp_task_id', 'aip_session_id', 'aip_task_id',
                'a2a_session_id', 'a2a_task_id', 'rpc_id', 'wutong_task_id'].map(field => [
                  field, [...new Set(rows.map(row => row[field]).filter(Boolean))],
                ])) };
          });
          return route.fulfill({ json: { schema_version: 2, capture_status: 'CAPTURED', record_count: 4,
            records, summary, truncated: false } });
        }
      }
      unexpected.push(`${request.method()} ${url.pathname}`);
      return route.fulfill({ status: 503, body: 'unexpected' });
    });
    try {
      const page = await context.newPage();
      page.setDefaultTimeout(5000);
      page.on('pageerror', err => errors.push(err.message));
      const entry = mode === 'protocol' ? '?page=protocol'
        : mode === 'defense' ? `?page=defense&project=${projectId}`
        : mode === 'reader' ? `?page=reader&project=${projectId}&file=${readerFile}` : '?page=companion';
      if (mode === 'defense') await page.clock.install({ time: new Date('2026-11-28T00:00:00Z') });
      if (mode === 'library' || mode === 'report') await context.addInitScript(id => localStorage.setItem('yanban_recent_research_v1', id), projectId);
      await page.goto(`${origin}/${entry}${width === 390 ? '&dark=1' : ''}`);
      if (mode === 'sample') {
        const open = page.getByRole('button', { name: '打开离线示例', exact: true });
        await open.focus();
        await open.press('Enter');
        await page.getByRole('heading', { name: '多智能体怎样协作？', exact: true }).waitFor();
        const startedWith = requests.length;
        assert.ok((await page.getByRole('link', { name: /查看论文原文/u }).count()) >= 2);
        await page.getByText('展开摘要证据', { exact: true }).first().click();
        await page.getByText(/AutoGen is an open-source framework/u).waitFor();
        assert.equal(await page.getByText('未知', { exact: true }).count(), 1);
        const md = await downloadText(page, '导出示例 Markdown');
        for (const token of ['离线示例', 'AutoGen', 'CAMEL', '未知', 'https://arxiv.org/abs/2308.08155v2', 'CC BY 4.0']) assert.ok(md.includes(token), token);
        assert.equal(requests.length, startedWith);
        await screenshot(page, `candidate-sample-${width}`);
        await assertDarkCanvas(page, `sample@${width}`);
        await page.reload();
        await page.getByRole('heading', { name: '多智能体怎样协作？', exact: true }).waitFor();
        assert.equal(requests.length, startedWith);
        await page.getByRole('button', { name: '返回科研工作台', exact: true }).click();
        await page.getByRole('textbox', { name: '研究问题' }).waitFor();
        await screenshot(page, `candidate-companion-${width}`);
      } else if (mode === 'research') {
        const composer = page.getByPlaceholder('说说你想研究什么…');
        await composer.fill(draft);
        await page.getByRole('button', { name: '发送', exact: true }).click();
        await page.getByText('可比较', { exact: true }).waitFor();
        assert.equal(await page.locator('form input[name="external-field"]').count(), 0, 'external rich text must not add interactive form fields');
        await page.getByRole('link', { name: '[1]', exact: true }).click();
        await page.getByTestId('cite-grounded').waitFor();
        const filters = page.getByTestId('filter-bar');
        const byCitations = filters.locator('select').filter({ has: page.getByRole('option', { name: '按被引', exact: true }) });
        await byCitations.selectOption('citations');
        const minimum = filters.locator('select').filter({ has: page.getByRole('option', { name: '被引不限', exact: true }) });
        await minimum.selectOption('10');
        const resultIds = await page.locator('[id^="paper-"]').evaluateAll(nodes => nodes.map(node => node.id));
        assert.deepEqual(resultIds, ['paper-2', 'paper-1']);
        for (const [format, label] of [['csv', '导出 CSV'], ['ris', '导出 RIS'], ['bib', 'BibTeX']]) {
          const [file] = await Promise.all([
            page.waitForEvent('download'),
            filters.getByRole('link', { name: label, exact: true }).click(),
          ]);
          assert.equal(file.suggestedFilename(), `papers.${format}`);
          assert.equal(await fs.readFile(await file.path(), 'utf8'), `${otherPaper.title}\n${paper.title}\n`);
        }
        if (width < 1024) await page.getByRole('button', { name: '关闭论文面板', exact: true }).click();
        await page.getByRole('link', { name: '[1]', exact: true }).click();
        const alternative = page.getByTestId('cite-misnumbered');
        const alternativeLink = alternative.getByRole('link', { name: `第 2 篇《${otherPaper.title}》`, exact: true });
        assert.equal(await alternativeLink.getAttribute('href'), '#paper-2');
        await alternativeLink.click();
        assert.equal(await page.locator('#paper-2').getByText(otherPaper.title, { exact: true }).count(), 1);
        await filters.getByRole('checkbox', { name: '只要 OA', exact: true }).check();
        await alternative.getByText(`《${otherPaper.title}》（不在当前列表）`, { exact: false }).waitFor();
        assert.equal(await alternative.getByRole('link').count(), 0);
        await minimum.selectOption('200');
        assert.equal(await filters.getByRole('link', { name: /导出 CSV|导出 RIS|BibTeX/u }).count(), 0);
        await minimum.selectOption('0');
        await filters.getByRole('checkbox', { name: '只要 OA', exact: true }).uncheck();
        await byCitations.selectOption('relevance');
        const rejectedRequests = () => requests.filter(r => r.startsWith('GET /companion/paper/')).length;
        const readCount = rejectedRequests();
        page.once('dialog', dialog => dialog.accept('排除理由'));
        await page.getByRole('button', { name: '不感兴趣', exact: true }).first().click();
        await page.getByText('本次论文标记未确认保存，请刷新核对后再试。', { exact: true }).waitFor();
        assert.equal(await page.getByTestId('card-restore').count(), 0);
        assert.equal(rejectedRequests(), readCount);
        await page.getByRole('button', { name: '跨论文对比表', exact: true }).click();
        const compare = page.getByRole('button', { name: '开始比较', exact: true });
        assert.equal(await compare.isEnabled(), false);
        await page.getByRole('checkbox', { name: paper.title, exact: true }).check();
        assert.equal(await compare.isEnabled(), false);
        await page.getByRole('checkbox', { name: otherPaper.title, exact: true }).check();
        await compare.click();
        await page.getByText('查看摘要证据', { exact: true }).first().press('Enter');
        await page.getByRole('cell').getByText(quote, { exact: true }).waitFor();
        await page.getByRole('cell', { name: '未知', exact: true }).first().waitFor();
        assert.equal(await page.getByText('无来源数字', { exact: true }).count(), 0);
        const md = await downloadText(page, '导出对比证据 Markdown');
        for (const token of [intent.topic, paper.title, otherPaper.title, quote, '未知', paper.url]) assert.ok(md.includes(token), token);
        assert.ok(!md.includes('无来源数字'));
        assert.ok(!md.includes(unselectedPaper.title));
        await screenshot(page, `candidate-evidence-${width}`);
        await page.reload();
        await page.getByRole('button', { name: '继续上次研究', exact: true }).click();
        await page.getByText(draft, { exact: true }).waitFor();
        assert.ok(requests.includes(`GET /companion/report/${projectId}/latest`));
        assert.equal(await page.getByRole('link', { name: '[1]', exact: true }).count(), 0);
        assert.equal(turns, 1);
        await composer.fill('继续比较这篇论文');
        await page.getByRole('button', { name: '发送', exact: true }).click();
        await page.getByText(/回复中断/u).waitFor();
        await page.getByRole('button', { name: '恢复问题到输入框', exact: true }).click();
        assert.equal(await composer.inputValue(), '继续比较这篇论文');
        assert.equal(turns, 2);
        assert.ok(!requests.includes('POST /companion/chat'));
        await screenshot(page, `candidate-resume-${width}`);
        if (width < 1024) await page.getByRole('button', { name: '论文·知识库', exact: true }).click();
        await page.locator('[id^="paper-"]').first().getByRole('button', { name: '精读批注', exact: true }).click();
        await page.waitForURL(/page=reader/u);
        await page.locator('#reader-article section').waitFor();
        assert.equal(new URL(page.url()).searchParams.get('project'), projectId);
        assert.equal(new URL(page.url()).searchParams.get('file'), readerFile);
      } else if (mode === 'report') {
        const switchProject = async expectedProject => {
          if (width < 1024) {
            const closeDrawer = page.getByRole('button', { name: '关闭论文面板', exact: true });
            if (await closeDrawer.isVisible()) await closeDrawer.click();
          }
          const paperLoaded = page.waitForRequest(request => request.method() === 'GET'
            && new URL(request.url()).pathname === `/companion/paper/${expectedProject}`);
          await page.getByPlaceholder('说说你想研究什么…').fill('切换到另一项研究');
          await page.getByRole('button', { name: '发送', exact: true }).click();
          await paperLoaded;
          await page.getByText('已切换到另一项研究。', { exact: true }).last().waitFor();
        };
        await page.getByRole('button', { name: '继续上次研究', exact: true }).click();
        const reportView = page.locator('.report-view');
        await reportView.getByText(originalMethod, { exact: true }).waitFor({ state: 'attached' });
        if (width < 1024) await page.getByRole('button', { name: '论文·知识库', exact: true }).click();
        await reportView.getByText(originalMethod, { exact: true }).waitFor();
        assert.ok(requests.includes(`GET /companion/report/${projectId}/latest`));
        const suggestions = page.getByTestId('report-suggestions');
        await suggestions.getByText('还没有修改建议', { exact: false }).waitFor();
        const methodSection = reportView.locator('[data-section="方法对比"]');
        await methodSection.getByPlaceholder('想怎么改这一节？可留空').fill('补充验证边界');
        await methodSection.getByRole('button', { name: '生成改写建议', exact: true }).click();
        await suggestions.getByText('待审核', { exact: true }).waitFor();
        assert.equal(await reportView.getByText(originalMethod, { exact: true }).count(), 1, '预览不能静默改写原稿');
        assert.ok(requests.some(request => request === `POST /companion/report/${projectId}/section`));
        await screenshot(page, `candidate-report-preview-${width}`, true);
        await suggestions.getByRole('button', { name: '采纳建议', exact: true }).click();
        await reportView.getByText(previewMethod, { exact: true }).waitFor();
        await suggestions.getByRole('button', { name: '回退采纳', exact: true }).click();
        await reportView.getByText(originalMethod, { exact: true }).waitFor();
        await suggestions.getByText('已回退', { exact: true }).waitFor();

        await methodSection.getByRole('button', { name: '生成改写建议', exact: true }).click();
        await suggestions.getByRole('button', { name: '拒绝建议', exact: true }).click();
        await suggestions.getByText('已拒绝', { exact: true }).waitFor();
        assert.equal(await reportView.getByText(originalMethod, { exact: true }).count(), 1);
        const [docx] = await Promise.all([
          page.waitForEvent('download'),
          page.getByRole('button', { name: '导出 DOCX 副本', exact: true }).click(),
        ]);
        assert.ok(docx.suggestedFilename().endsWith('.docx'));
        assert.equal(await fs.readFile(await docx.path(), 'utf8'), 'fixture-docx');
        const [latex] = await Promise.all([
          page.waitForEvent('download'),
          page.getByRole('button', { name: '导出 LaTeX 源码', exact: true }).click(),
        ]);
        assert.ok(latex.suggestedFilename().endsWith('.latex.zip'));
        assert.equal(await fs.readFile(await latex.path(), 'utf8'), 'fixture-latex-zip');
        await page.getByRole('button', { name: '结构体检', exact: true }).click();
        await page.getByText('结构体检：错误 0 · 警告 6 · 提示 1（规则检查，不替代人工审稿）', { exact: true }).waitFor();
        const staleExportStarted = new Promise(resolve => { reportExportStarted = resolve; });
        delayNextReportExport = true;
        await page.getByRole('button', { name: '导出 DOCX 副本', exact: true }).click();
        await staleExportStarted;
        await switchProject(alternateProjectId);
        releaseReportExport();
        await page.waitForLoadState('networkidle');
        await switchProject(projectId);
        if (width < 1024 && !(await reportView.isVisible())) {
          await page.getByRole('button', { name: '论文·知识库', exact: true }).click();
        }
        await reportView.getByText(originalMethod, { exact: true }).waitFor();
        assert.equal(await page.getByText('DOCX 副本已导出，原稿未改动。', { exact: true }).count(), 0,
          '项目切换后，旧 DOCX 导出的成功消息不得写入当前项目');
        await screenshot(page, `candidate-report-review-${width}`, true);

        await page.reload();
        await page.getByRole('button', { name: '继续上次研究', exact: true }).click();
        await reportView.getByText(originalMethod, { exact: true }).waitFor({ state: 'attached' });
        if (width < 1024) await page.getByRole('button', { name: '论文·知识库', exact: true }).click();
        await reportView.getByText(originalMethod, { exact: true }).waitFor();
        await suggestions.getByText('已回退', { exact: true }).waitFor();
        await suggestions.getByText('已拒绝', { exact: true }).waitFor();

        const staleGetStarted = new Promise(resolve => { suggestionGetStarted = resolve; });
        delayNextSuggestionGet = true;
        await suggestions.getByRole('button', { name: '刷新建议历史', exact: true }).click();
        await staleGetStarted;
        assert.equal(delayedSuggestionSnapshot.body, initialReportBody);
        assert.equal(delayedSuggestionSnapshot.ledger.history.filter(event => event.type === 'review' && event.decision === 'accept').length, 1);
        assert.ok(delayedSuggestionSnapshot.ledger.history.some(event => event.type === 'rollback'));
        await methodSection.getByPlaceholder('想怎么改这一节？可留空').fill('补充验证边界');
        await methodSection.getByRole('button', { name: '生成改写建议', exact: true }).click();
        await suggestions.getByRole('button', { name: '采纳建议', exact: true }).click();
        await reportView.getByText(previewMethod, { exact: true }).waitFor();
        releaseSuggestionGet();
        await page.waitForLoadState('networkidle');
        assert.equal(await reportView.getByText(previewMethod, { exact: true }).count(), 1, '迟到的旧建议 GET 不能覆盖刚采纳的正文');
        assert.equal(await reportView.getByText(originalMethod, { exact: true }).count(), 0, '旧快照不能恢复旧正文');
        assert.equal(await suggestions.getByText('待审核', { exact: true }).count(), 0, '迟到的旧快照不能恢复待审核状态');
        assert.ok(await suggestions.getByRole('button', { name: '回退采纳', exact: true }).isVisible());

        await suggestions.getByRole('button', { name: '刷新建议历史', exact: true }).click();
        await page.getByText('建议历史已刷新。', { exact: true }).waitFor();
        assert.equal(requests.filter(request => request === `GET /companion/report/${projectId}/suggestions`).length, 4);

        await suggestions.getByRole('button', { name: '回退采纳', exact: true }).click();
        await reportView.getByText(originalMethod, { exact: true }).waitFor();
        await methodSection.getByPlaceholder('想怎么改这一节？可留空').fill('补充验证边界');
        await methodSection.getByRole('button', { name: '生成改写建议', exact: true }).click();
        await suggestions.getByRole('button', { name: '采纳建议', exact: true }).waitFor();
        const staleReviewStarted = new Promise(resolve => { suggestionReviewStarted = resolve; });
        delayNextSuggestionReview = true;
        await suggestions.getByRole('button', { name: '采纳建议', exact: true }).click();
        await staleReviewStarted;
        assert.equal(delayedSuggestionReviewSnapshot.body, initialReportBody.replace(originalMethod, previewMethod));
        assert.equal(await page.getByRole('button', { name: '生成综述报告', exact: true }).isEnabled(), false,
          '审核建议未返回时不得同时启动整篇生成');
        releaseSuggestionReview();
        await page.waitForLoadState('networkidle');
        await reportView.getByText(previewMethod, { exact: true }).waitFor();
        assert.equal(await reportView.getByText(originalMethod, { exact: true }).count(), 0);
        assert.equal(await suggestions.getByText('待审核', { exact: true }).count(), 0);
        assert.ok(await suggestions.getByRole('button', { name: '回退采纳', exact: true }).isVisible());

        await suggestions.getByRole('button', { name: '回退采纳', exact: true }).click();
        await reportView.getByText(originalMethod, { exact: true }).waitFor();
        await methodSection.getByPlaceholder('想怎么改这一节？可留空').fill('补充验证边界');
        await methodSection.getByRole('button', { name: '生成改写建议', exact: true }).click();
        await suggestions.getByRole('button', { name: '采纳建议', exact: true }).waitFor();
        const switchedProjectReviewStarted = new Promise(resolve => { suggestionReviewStarted = resolve; });
        delayNextSuggestionReview = true;
        await suggestions.getByRole('button', { name: '采纳建议', exact: true }).click();
        await switchedProjectReviewStarted;
        if (width < 1024) await page.getByRole('button', { name: '关闭论文面板', exact: true }).click();
        await page.getByPlaceholder('说说你想研究什么…').fill('切换到另一项研究');
        await page.getByRole('button', { name: '发送', exact: true }).click();
        await page.getByText('已切换到另一项研究。', { exact: true }).waitFor();
        assert.ok(requests.includes(`GET /companion/intent/plan/${alternateProjectId}`));
        assert.ok(requests.includes(`GET /companion/paper/${alternateProjectId}`));
        releaseSuggestionReview();
        await page.waitForLoadState('networkidle');
        assert.equal(await reportView.getByText(originalMethod, { exact: true }).count(), 1,
          '项目切换后，旧项目的迟到审核响应不得改写当前报告');
        assert.equal(await reportView.getByText(previewMethod, { exact: true }).count(), 0);
        assert.equal(await suggestions.getByText('待审核', { exact: true }).count(), 1,
          '旧项目的迟到审核响应不得改写当前建议账本');
        assert.equal(await page.getByText('建议已采纳，可随时回退；审核历史已保留。', { exact: true }).count(), 0);

        await switchProject(projectId);
        if (width < 1024 && !(await suggestions.isVisible())) {
          await page.getByRole('button', { name: '论文·知识库', exact: true }).click();
        }
        await suggestions.getByRole('button', { name: '刷新建议历史', exact: true }).click();
        await page.getByText('建议历史已刷新。', { exact: true }).waitFor();
        await suggestions.getByRole('button', { name: '回退采纳', exact: true }).click();
        await reportView.getByText(originalMethod, { exact: true }).waitFor();

        await methodSection.getByPlaceholder('想怎么改这一节？可留空').fill('补充验证边界');
        const staleSectionStarted = new Promise(resolve => { sectionStarted = resolve; });
        delayNextSection = true;
        await methodSection.getByRole('button', { name: '生成改写建议', exact: true }).click();
        await staleSectionStarted;
        await switchProject(alternateProjectId);
        await switchProject(projectId);
        if (width < 1024 && !(await methodSection.isVisible())) {
          await page.getByRole('button', { name: '论文·知识库', exact: true }).click();
        }
        await reportView.getByText(originalMethod, { exact: true }).waitFor();
        assert.equal(await methodSection.getByRole('button', { name: /生成改写建议|生成建议中…/u, exact: true }).isEnabled(), true,
          '项目切换后，旧改写请求不得继续锁住新项目的 ReportView');
        releaseSection();
        await page.waitForLoadState('networkidle');
        assert.equal(await methodSection.getByRole('button', { name: '生成改写建议', exact: true }).isEnabled(), true);

        const staleFailedGetStarted = new Promise(resolve => { suggestionGetStarted = resolve; });
        delayNextSuggestionGet = true;
        failNextSuggestionGet = true;
        await suggestions.getByRole('button', { name: '刷新建议历史', exact: true }).click();
        await staleFailedGetStarted;
        const staleFailedDone = Promise.race([
          page.waitForResponse(response => response.request().method() === 'GET'
            && new URL(response.url()).pathname === `/companion/report/${projectId}/suggestions`
            && response.status() === 500),
          page.waitForEvent('requestfailed', request => request.method() === 'GET'
            && new URL(request.url()).pathname === `/companion/report/${projectId}/suggestions`),
        ]);
        await switchProject(alternateProjectId);
        await switchProject(projectId);
        if (width < 1024 && !(await suggestions.isVisible())) {
          await page.getByRole('button', { name: '论文·知识库', exact: true }).click();
        }
        releaseSuggestionGet();
        await staleFailedDone;
        await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
        assert.equal(await page.getByText('建议历史刷新失败：建议历史暂时不可用', { exact: true }).count(), 0,
          '项目切换后，旧建议 GET 的失败提示不得写入新项目');

        await page.getByRole('button', { name: '生成综述报告', exact: true }).click();
        await page.getByTestId('report-brief').waitFor();
        const streamRequestsBeforeBrief = requests.filter(request => request === `POST /companion/report/${projectId}/stream`
          || request === `POST /companion/report/${alternateProjectId}/stream`).length;
        const delayedBriefStarted = new Promise(resolve => { briefStarted = resolve; });
        delayNextBrief = true;
        await page.getByTestId('brief-skip').click();
        await delayedBriefStarted;
        const generateButton = page.getByRole('button', { name: /生成综述报告|写作中…/u, exact: true }).first();
        const briefLocksWrites = await generateButton.isDisabled()
          && await methodSection.getByRole('button', { name: '生成改写建议', exact: true }).isDisabled();
        await switchProject(alternateProjectId);
        releaseBrief();
        await page.waitForLoadState('networkidle');
        const streamRequestsAfterBrief = requests.filter(request => request === `POST /companion/report/${projectId}/stream`
          || request === `POST /companion/report/${alternateProjectId}/stream`).length;
        assert.deepEqual({ briefLocksWrites, streamDelta: streamRequestsAfterBrief - streamRequestsBeforeBrief },
          { briefLocksWrites: true, streamDelta: 0 },
          '简报提交必须参与写锁，且迟到响应不得在另一个项目启动生成流');
        assert.equal(await page.getByText(/综述没写成：/u, { exact: false }).count(), 0);
      } else if (mode === 'reader') {
        await page.locator('#reader-article section').waitFor();
        await page.getByText('共享计划协调每个智能体。1', { exact: true }).waitFor();
        const sentenceAction = page.getByRole('button', { name: '为摘要第 1 句添加批注', exact: true });
        await sentenceAction.focus();
        await sentenceAction.press('Enter');
        await page.getByRole('button', { name: '方法', exact: true }).click();
        const note = '这里的方法边界需要结合实验设置复核。';
        await page.getByPlaceholder(/写下你的观点/u).fill(note);
        await page.getByRole('button', { name: '提交批注', exact: true }).click();
        await page.getByRole('button', { name: note, exact: true }).waitFor();
        await page.getByRole('button', { name: note, exact: true }).click();
        assert.ok((await page.locator('[id="s-abstract:0-0"]').getAttribute('class')).includes('ring-primary-300'));
        await page.getByRole('button', { name: '原文', exact: true }).click();
        assert.equal(await page.getByText('共享计划协调每个智能体。1', { exact: true }).count(), 0);
        await page.getByRole('button', { name: '删除', exact: true }).click();
        await page.getByRole('button', { name: note, exact: true }).waitFor({ state: 'detached' });
        await screenshot(page, `candidate-reader-${width}`);
      } else if (mode === 'library') {
        const nav = page.getByRole('button', { name: '文献库', exact: true });
        await nav.focus();
        await nav.press('Enter');
        await page.getByRole('heading', { name: '文献库', exact: true }).waitFor();
        await page.getByTestId('library-terms').getByText('multi-agent', { exact: true }).waitFor();
        assert.equal(await page.getByRole('textbox', { name: '项目 ID', exact: true }).inputValue(), projectId);
        assert.ok(requests.includes(`GET ${libraryBase}/terms`));
        assert.ok(requests.includes(`GET /companion/writing/${projectId}/guide`));
        const writingGuide = page.getByTestId('library-writing-guide');
        await writingGuide.getByText('人工负责', { exact: true }).waitFor();
        await writingGuide.getByText('已核验 3 格 · 未知 1 格', { exact: false }).waitFor();
        const [writingDownload] = await Promise.all([
          page.waitForEvent('download'),
          writingGuide.getByRole('button', { name: '导出写作工作稿 MD', exact: true }).click(),
        ]);
        assert.equal(writingDownload.suggestedFilename(), `yanban-writing-${projectId}.md`);
        assert.equal(await fs.readFile(await writingDownload.path(), 'utf8'), '# 写作工作稿\n人工成文\n');

        await page.goto(`${origin}/?page=library&project=${projectId}`);
        await page.getByTestId('library-terms').getByText('multi-agent', { exact: true }).waitFor();
        const search = page.getByRole('textbox', { name: '项目文献搜索', exact: true });
        await search.fill('plan');
        await search.press('Enter');
        const results = page.getByTestId('library-search-results');
        await results.getByText('元数据', { exact: true }).waitFor();
        await results.getByText('批注', { exact: true }).waitFor();
        await results.getByText('术语', { exact: true }).waitFor();
        assert.ok(requests.includes(`GET ${libraryBase}/search`));

        await page.getByRole('checkbox', { name: '全文检索', exact: true }).check();
        await page.getByRole('button', { name: '搜索', exact: true }).click();
        await results.getByText('A shared plan coordinates each agent.', { exact: true }).waitFor();
        await results.getByText('第 2 页', { exact: true }).waitFor();
        assert.ok(requests.includes(`GET ${libraryBase}/fulltext`));
        await page.getByRole('checkbox', { name: '全文检索', exact: true }).uncheck();

        await search.fill('服务故障');
        await page.getByRole('button', { name: '搜索', exact: true }).click();
        await page.getByRole('alert').getByText('检索服务暂不可用', { exact: true }).waitFor();
        await search.fill('plan');
        await page.getByRole('button', { name: '搜索', exact: true }).click();
        await results.getByText('元数据', { exact: true }).waitFor();

        await results.getByRole('button', { name: '查看论文详情', exact: true }).click();
        const detail = page.getByTestId('library-paper-detail');
        await detail.getByRole('heading', { name: paper.title, exact: true }).waitFor();
        await detail.getByTestId('metric-impact_factor').getByText('未知·来源缺失', { exact: true }).waitFor();
        await detail.getByText(libraryPaper.annotations[0].note, { exact: true }).waitFor();
        assert.ok(requests.includes(`GET ${libraryBase}/annotations`));

        await detail.getByRole('button', { name: '离线分类（不调用模型）', exact: true }).click();
        await detail.getByTestId('library-classification').getByText('人工智能', { exact: true }).waitFor();
        await detail.getByRole('textbox', { name: '补充期刊名', exact: true }).fill('User supplied journal');
        await detail.getByRole('button', { name: '保存用户指标', exact: true }).click();
        await detail.getByTestId('metric-journal_title').getByText(/自填·非权威/u).waitFor();

        const term = page.getByRole('textbox', { name: '术语', exact: true });
        await term.fill('planner');
        await page.getByRole('textbox', { name: '译文', exact: true }).fill('规划器');
        await page.getByRole('button', { name: '新增术语', exact: true }).click();
        await page.getByTestId('library-terms').getByText('planner', { exact: true }).waitFor();

        const duplicates = page.getByRole('button', { name: '开始查重', exact: true });
        await page.getByRole('spinbutton', { name: '查重阈值', exact: true }).fill('0.9');
        await duplicates.click();
        assert.equal(await duplicates.isDisabled(), true, '查重请求中必须禁用重复提交');
        const duplicateList = page.getByTestId('library-duplicates');
        await duplicateList.getByText('94%', { exact: true }).waitFor();
        await duplicateList.getByText(`${paper.id} ↔ ${otherPaper.id}`, { exact: true }).waitFor();

        const exportButton = page.getByRole('button', { name: '导出整库 ZIP', exact: true });
        const [zip] = await Promise.all([
          page.waitForEvent('download'),
          exportButton.click(),
        ]);
        assert.equal(zip.suggestedFilename(), `library-${projectId}.zip`);
        assert.deepEqual(await fs.readFile(await zip.path()), importBytes);

        const importPicker = page.getByLabel('选择文献库 ZIP', { exact: true });
        await page.getByRole('button', { name: '导出 XMind', exact: true }).focus();
        await page.getByRole('button', { name: '导出 XMind', exact: true }).press('Tab');
        assert.equal(await importPicker.evaluate(element => element === document.activeElement), true, 'ZIP 选择器必须可由 Tab 到达');
        await importPicker.setInputFiles({
          name: 'library.zip', mimeType: 'application/zip', buffer: importBytes,
        });
        const importWarning = page.getByTestId('library-import-warning');
        await importWarning.getByText('将替换该项目文献、批注、翻译、术语与缓存PDF；项目对话/事件/笔记保留', { exact: true }).waitFor();
        await screenshot(page, `candidate-library-import-${width}`, true);
        assert.equal(requests.filter(request => request === `POST ${libraryBase}/import`).length, 0);
        await page.getByRole('button', { name: '确认替换并导入', exact: true }).click();
        await page.getByTestId('library-import-summary').waitFor();
        assert.ok((await page.getByTestId('library-import-summary').textContent()).includes('论文 2'));
        assert.equal(requests.filter(request => request === `POST ${libraryBase}/import`).length, 1);

        await screenshot(page, `candidate-library-${width}`, true);
        const manualProject = '123456abcdef';
        await page.getByRole('textbox', { name: '项目 ID', exact: true }).fill(manualProject);
        await page.getByRole('button', { name: '加载项目', exact: true }).click();
        await page.waitForURL(`**/?page=library&project=${manualProject}`);
        assert.ok(requests.includes(`GET /companion/library/${manualProject}/terms`));
      } else if (mode === 'defense') {
        await page.getByRole('heading', { name: '答辩模式', exact: true }).waitFor();
        await page.getByText('在线 · 工作台可用', { exact: true }).waitFor();
        if (width === 390) {
          const initialTheme = await page.evaluate(() => ({
            dark: document.documentElement.classList.contains('dark'),
            filter: getComputedStyle(document.documentElement).filter,
            background: getComputedStyle(document.querySelector('#root > div')).backgroundColor,
            foreground: getComputedStyle(document.body).color,
            themeColor: document.querySelector('meta[name="theme-color"]').content,
          }));
          assert.equal(initialTheme.dark, true);
          assert.equal(initialTheme.filter, 'none', 'dark theme must not invert the entire application');
          assert.equal(initialTheme.background, 'rgb(15, 23, 42)');
          assert.equal(initialTheme.foreground, 'rgb(226, 232, 240)');
          assert.equal(initialTheme.themeColor, '#0f172a');
          await page.getByRole('button', { name: '外观主题：深色；点击切换为浅色', exact: true }).click();
          assert.equal(await page.locator('html').evaluate(node => node.classList.contains('dark')), false);
          await page.getByRole('button', { name: '外观主题：浅色；点击跟随系统', exact: true }).click();
          await page.emulateMedia({ colorScheme: 'dark' });
          await page.waitForFunction(() => document.documentElement.classList.contains('dark'));
          await page.emulateMedia({ colorScheme: 'light' });
          await page.waitForFunction(() => !document.documentElement.classList.contains('dark'));
          await page.getByRole('button', { name: '外观主题：跟随系统；当前浅色；点击固定深色', exact: true }).click();
          await page.emulateMedia({ colorScheme: 'light' });
          assert.equal(await page.locator('html').evaluate(node => node.classList.contains('dark')), true);
          await page.getByRole('button', { name: '外观主题：深色；点击切换为浅色', exact: true }).click();
          await page.emulateMedia({ colorScheme: 'dark' });
          assert.equal(await page.locator('html').evaluate(node => node.classList.contains('dark')), false);
          await page.getByRole('button', { name: '外观主题：浅色；点击跟随系统', exact: true }).click();
          await page.waitForFunction(() => document.documentElement.classList.contains('dark'));
          await page.emulateMedia({ colorScheme: 'light' });
        }
        const materials = page.getByRole('region', { name: '材料指纹', exact: true });
        await materials.getByTestId('defense-entry-sha').waitFor();
        const fingerprint = {
          entry: await materials.getByTestId('defense-entry-sha').textContent(),
          bundle: await materials.getByTestId('defense-bundle-sha').textContent(),
          deployment: await materials.getByTestId('defense-deployment-sha').textContent(),
          package: await materials.getByTestId('defense-package-sha').textContent(),
        };
        if (defenseFingerprint) assert.deepEqual(fingerprint, defenseFingerprint);
        else defenseFingerprint = fingerprint;
        assert.equal(fingerprint.entry, 'a'.repeat(64));
        assert.equal(fingerprint.bundle, 'b'.repeat(64));
        assert.equal(fingerprint.deployment, '未知');
        assert.equal(fingerprint.package, 'e'.repeat(64));
        assert.equal(requests.filter(request => request === `GET /companion/defense/manifest`).length, 1);

        const timer = page.getByTestId('presentation-timer');
        assert.equal((await timer.textContent()).trim(), '05:00');
        await page.getByRole('button', { name: '开始计时', exact: true }).click();
        await page.clock.setSystemTime(new Date('2026-11-29T00:00:00Z'));
        await page.clock.runFor(65_000);
        assert.equal((await timer.textContent()).trim(), '03:55');
        await page.getByRole('button', { name: '暂停计时', exact: true }).click();
        await page.clock.runFor(5_000);
        assert.equal((await timer.textContent()).trim(), '03:55');
        await page.getByRole('button', { name: '重置计时', exact: true }).click();
        assert.equal((await timer.textContent()).trim(), '05:00');

        const drill = page.getByRole('button', { name: '开始 15 秒切换演练', exact: true });
        await drill.focus();
        await drill.press('Enter');
        await page.getByTestId('switch-countdown').waitFor();
        await page.clock.setSystemTime(new Date('2026-11-30T00:00:00Z'));
        await page.clock.runFor(15_000);
        await page.getByRole('heading', { name: '多智能体怎样协作？', exact: true }).waitFor();
        await page.getByText('离线示例 · 不是实时结果', { exact: true }).waitFor();
        const offlineRequests = requests.length;
        await page.getByText('展开摘要证据', { exact: true }).first().click();
        await page.getByText(/AutoGen is an open-source framework/u).waitFor();
        await page.getByRole('region', { name: '答辩展示', exact: true }).getByText('未知', { exact: true }).waitFor();
        assert.equal(requests.length, offlineRequests);
        await screenshot(page, `candidate-defense-offline-${width}`);

        await context.setOffline(true);
        await page.getByRole('button', { name: '在线工作台', exact: true }).click();
        await page.getByText('热点不可用 · 已切换离线示例', { exact: true }).waitFor();
        await page.getByRole('button', { name: '开始 15 秒切换演练', exact: true }).click();
        assert.equal(await page.getByTestId('switch-countdown').count(), 0);
        await page.getByRole('heading', { name: '多智能体怎样协作？', exact: true }).waitFor();
        await context.setOffline(false);
        const pendingHealthStarted = new Promise(resolve => { healthStarted = resolve; });
        delayNextHealth = true;
        await page.getByRole('button', { name: '在线工作台', exact: true }).click();
        await pendingHealthStarted;
        await page.getByRole('button', { name: '离线示例', exact: true }).click();
        const staleHealthSettled = Promise.race([
          page.waitForResponse(response => new URL(response.url()).pathname === '/health'),
          page.waitForEvent('requestfailed', request => new URL(request.url()).pathname === '/health'),
        ]);
        releaseHealth();
        await staleHealthSettled;
        await page.clock.runFor(1_000);
        await page.getByRole('heading', { name: '多智能体怎样协作？', exact: true }).waitFor();
        assert.equal(await page.getByText('在线 · 真实工作流', { exact: true }).count(), 0);
        await page.getByRole('button', { name: '重新检测在线状态', exact: true }).click();
        await page.getByText('在线 · 工作台可用', { exact: true }).waitFor();
        await page.getByRole('button', { name: '进入科研工作台', exact: true }).click();
        await page.getByRole('textbox', { name: '研究问题', exact: true }).waitFor();
        await page.getByRole('button', { name: '答辩模式', exact: true }).click();
        await page.getByRole('heading', { name: '答辩模式', exact: true }).waitFor();
        await screenshot(page, `candidate-defense-${width}`);
      } else if (mode === 'collaboration') {
        await page.getByRole('textbox', { name: '研究问题', exact: true }).fill(draft);
        await page.getByRole('button', { name: '发送', exact: true }).click();
        await page.getByRole('button', { name: '用此课题发起协作', exact: true }).click();
        assert.equal(await page.getByRole('textbox', { name: '协作研究主题', exact: true }).inputValue(), intent.topic);
        assert.ok(!requests.includes('POST /task'));
        await page.getByRole('button', { name: '下一步', exact: true }).click();
        await page.getByRole('button', { name: '跳过，去确认', exact: true }).click();
        await page.getByRole('button', { name: /提交给研伴/u }).click();
        const exporter = page.getByRole('button', { name: '导出协作记录', exact: true });
        await exporter.waitFor();
        assert.equal(new URL(page.url()).searchParams.get('task'), taskId);
        await page.locator('[data-stage="collect"]').getByText(/动态发现/u).waitFor();
        await page.locator('[data-stage="verify"]').getByText(/静态端点/u).waitFor();
        const trace = JSON.parse(await downloadText(page, '导出协作记录', '.json'));
        assert.equal(trace.task_id, taskId);
        assert.equal(trace.platform_verification, '待核对');
        assert.deepEqual(Object.fromEntries(trace.stages.map(s => [s.stage_key, s.state])), {
          collect: 'TaskState.Completed', verify: 'TaskState.Failed',
        });
        assert.ok(trace.stages.every(s => !('error' in s) && !('input' in s)));
        await screenshot(page, `candidate-collaboration-${width}`);
        await page.reload();
        await exporter.waitFor();
        assert.equal(requests.filter(r => r === 'POST /task').length, 1);
      } else {
        await page.getByText('暂无可核对的 AMP 数据，读取失败。', { exact: true }).waitFor();
        await page.getByRole('button', { name: '运行双协议演示', exact: true }).click();
        await page.getByText('AIP 调用未完成', { exact: true }).waitFor();
        await page.getByText('独立的对照结果', { exact: true }).waitFor();
        assert.equal(requests.filter(r => r === 'GET /protocol/a2a').length, 1);
        await page.getByText('CAPTURED · 已捕获 4 条记录', { exact: true }).waitFor();
        assert.match(currentDemoId, /^ui-protocol-/u);
        const tracePanel = page.getByRole('region', { name: '跨协议取证', exact: true });
        await tracePanel.getByText('t-aip-fixture', { exact: true }).waitFor();
        await tracePanel.getByText('rpc-a2a-fixture', { exact: true }).waitFor();
        assert.ok(await tracePanel.getByText('未捕获', { exact: true }).count() >= 3);
        await page.getByLabel('UTC 起始（可选）').fill('2026-11-28T00:00:00Z');
        await page.getByLabel('UTC 结束（可选）').fill('2026-11-29T00:00:00Z');
        await page.getByRole('button', { name: '查询取证', exact: true }).click();
        await page.getByText('CAPTURED · 已捕获 4 条记录', { exact: true }).waitFor();
        assert.deepEqual(traceWindows.at(-1), { start_at: '2026-11-28T00:00:00Z', end_at: '2026-11-29T00:00:00Z' });
        await page.getByLabel('界面任务 ID').fill('ui-protocol-missing');
        await page.getByRole('button', { name: '查询取证', exact: true }).click();
        await page.getByText('NOT_CAPTURED · 未捕获', { exact: true }).waitFor();
        await page.getByText(/梧桐平台记录需另行核对/u).waitFor();
        await screenshot(page, `candidate-protocol-${width}`);
        await assertDarkCanvas(page, `protocol@${width}`);
      }
      const size = await page.evaluate(() => ({ viewport: innerWidth, content: document.documentElement.scrollWidth }));
      assert.deepEqual(size, { viewport: width, content: width });
      assert.deepEqual(unexpected, []);
      assert.deepEqual(errors, []);
      console.log(JSON.stringify({ mode, width, height, requests, size, browser: browser.version() }));
    } finally { await context.close(); }
  }
}

async function main() {
  assert.ok(selected.length, `Select ${modes.join(', ')}`);
  await fs.access(path.join(dist, 'index.html'));
  if (out) await fs.access(out);
  const server = process.env.AIC_ORIGIN ? null : await assetsServer();
  const origin = process.env.AIC_ORIGIN || `http://127.0.0.1:${server.address().port}`;
  try {
    const browser = await chromium.launch({ channel: 'msedge', headless: true });
    try {
      for (const mode of selected) await run(browser, origin, mode);
    } finally { await browser.close(); }
  } finally { server?.close(); }
}

main().catch(err => { console.error(err); process.exitCode = 1; });
