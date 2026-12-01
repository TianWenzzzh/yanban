const assert = require('node:assert/strict');
const { createServer } = require('node:http');
const fs = require('node:fs/promises');
const path = require('node:path');
const { once } = require('node:events');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright-core');

const dist = path.resolve(process.env.AIC_DIST || path.join(__dirname, '../dist'));
const out = process.env.AIC_SHOTS;
const modes = ['sample', 'research', 'protocol', 'collaboration'];
const selected = process.argv[2] ? modes.filter(mode => mode === process.argv[2]) : modes;
const mime = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css' };
const projectId = 'abcdef012345';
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

async function screenshot(page, name) {
  if (out) await page.screenshot({ path: path.join(out, name + '.png'), animations: 'disabled' });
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
    await context.route('**/*', async route => {
      const request = route.request();
      const url = new URL(request.url());
      if (url.origin === origin && (url.pathname === '/' || url.pathname.startsWith('/assets/'))) return route.continue();
      requests.push(`${request.method()} ${url.pathname}`);
      if (url.origin !== origin) { unexpected.push(url.origin); return route.abort(); }
      if (url.pathname === '/companion/chat/steps') return route.fulfill({ json: { steps: [] } });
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
      if (mode === 'protocol') {
        if (url.pathname === '/amp/latest') return route.fulfill({ status: 503, body: 'unavailable' });
        if (url.pathname === '/protocol/aip') return route.abort('failed');
        if (url.pathname === '/protocol/a2a') return route.fulfill({ json: {
          face: 'A2A', round_trips: 2, elapsed_ms: 15, result_text: '独立的对照结果', endpoint: 'fixture', error: '',
        } });
      }
      unexpected.push(`${request.method()} ${url.pathname}`);
      return route.fulfill({ status: 503, body: 'unexpected' });
    });
    try {
      const page = await context.newPage();
      page.setDefaultTimeout(5000);
      page.on('pageerror', err => errors.push(err.message));
      const entry = mode === 'protocol' ? '?page=protocol' : '?page=companion';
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
        await page.getByText('梧桐平台记录需另行核对', { exact: true }).waitFor();
        await screenshot(page, `candidate-protocol-${width}`);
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
  const server = await assetsServer();
  const origin = `http://127.0.0.1:${server.address().port}`;
  try {
    const browser = await chromium.launch({ channel: 'msedge', headless: true });
    try {
      for (const mode of selected) await run(browser, origin, mode);
    } finally { await browser.close(); }
  } finally { server.close(); }
}

main().catch(err => { console.error(err); process.exitCode = 1; });
