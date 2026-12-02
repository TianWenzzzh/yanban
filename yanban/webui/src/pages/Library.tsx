import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { recentResearch } from "../lib/storage";
import { downloadResponse } from "../lib/download";

interface Metric {
  value?: unknown;
  source?: string | null;
  retrieved_at?: string | null;
  status?: string | null;
  authority?: string | null;
}
interface Annotation {
  id: number | string;
  paper_id?: string;
  kind?: string;
  note?: string;
  stale?: boolean;
  created_at?: string;
}
interface Term {
  id: number | string;
  term: string;
  translation?: string;
  definition?: string;
  source?: string;
  paper_id?: string | null;
}
interface Paper {
  id: string;
  title: string;
  year?: number;
  authors?: string[];
  abstract?: string;
  metrics?: Record<string, Metric>;
  user_metrics?: Record<string, unknown>;
  annotations?: Annotation[];
  translations?: unknown[];
}
interface SearchResult {
  paper_id?: string | null;
  title?: string;
  evidence_type?: string;
  field?: string;
  evidence?: string;
  snippet?: string;
  page?: number | null;
  section?: string | null;
  term?: Term;
}
interface DuplicatePair {
  a_paper_id: string;
  b_paper_id: string;
  score: number;
  basis?: string;
}
interface ImportSummary {
  papers?: number;
  annotations?: number;
  translations?: number;
  terms?: number;
  source_pdfs?: number;
}
interface WritingGuide {
  counts: { papers: number; abstracts: number; compared: number; verified: number; unknown: number };
  steps: { id: string; title: string; status: "ready" | "next" | "human"; detail: string }[];
}

const API = "/companion/library";
const METRIC_LABELS: Record<string, string> = {
  citation_count: "被引数",
  journal_title: "期刊名",
  journal_issn: "期刊 ISSN",
  oa_status: "开放获取状态",
  cas_partition: "CAS 分区",
  jcr: "JCR 分区",
  impact_factor: "影响因子",
};
const RESULT_LABELS: Record<string, string> = {
  paper: "元数据", title: "元数据", abstract: "元数据", annotation: "批注", term: "术语", fulltext: "全文",
};
const BUTTON = "min-h-9 rounded-lg bg-primary-600 px-3 py-1.5 text-[12.5px] font-medium text-white hover:bg-primary-700 disabled:cursor-not-allowed disabled:opacity-40";
const SECONDARY = "min-h-9 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-[12.5px] text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-40";
const INPUT = "min-w-0 rounded-lg border border-gray-200 bg-white px-3 py-2 text-[13px] outline-none focus:border-primary-500 focus:ring-2 focus:ring-primary-100 disabled:opacity-50";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch { /* 非 JSON 错误保留状态码。 */ }
    throw new Error(detail);
  }
  return await response.json() as T;
}

function displayValue(value: unknown): string {
  if (value == null || value === "") return "未知·来源缺失";
  if (typeof value === "number" && !Number.isFinite(value)) return "未知·来源缺失";
  return typeof value === "object" ? JSON.stringify(value) : String(value);
}

function Section({ title, description, children }: { title: string; description?: string; children: ReactNode }) {
  return (
    <section className="card min-w-0 p-3.5 sm:p-4">
      <h2 className="text-[14px] font-semibold text-gray-800">{title}</h2>
      {description && <p className="mt-0.5 text-[11.5px] leading-5 text-gray-500">{description}</p>}
      <div className="mt-3 min-w-0">{children}</div>
    </section>
  );
}

export default function Library() {
  const initialProject = new URLSearchParams(window.location.search).get("project") || recentResearch() || "";
  const [projectInput, setProjectInput] = useState(initialProject);
  const [loadedProject, setLoadedProject] = useState<string | null>(null);
  const [terms, setTerms] = useState<Term[]>([]);
  const [query, setQuery] = useState("");
  const [fulltext, setFulltext] = useState(false);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [searched, setSearched] = useState(false);
  const [detail, setDetail] = useState<Paper | null>(null);
  const [classification, setClassification] = useState<Record<string, unknown> | null>(null);
  const [metricKey, setMetricKey] = useState("journal_title");
  const [metricValue, setMetricValue] = useState("");
  const [termDraft, setTermDraft] = useState({ term: "", translation: "", definition: "", paper_id: "" });
  const [threshold, setThreshold] = useState("0.85");
  const [duplicates, setDuplicates] = useState<DuplicatePair[]>([]);
  const [duplicatesChecked, setDuplicatesChecked] = useState(false);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importSummary, setImportSummary] = useState<ImportSummary | null>(null);
  const [writingGuide, setWritingGuide] = useState<WritingGuide | null>(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const busyRef = useRef(false);
  const importInput = useRef<HTMLInputElement>(null);
  const disabled = Boolean(busy);
  const projectPath = loadedProject ? `${API}/${encodeURIComponent(loadedProject)}` : "";

  const perform = useCallback(async (label: string, task: () => Promise<void>) => {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(label);
    setError("");
    setNotice("");
    try {
      await task();
    } catch (e) {
      setError((e as Error).message || "操作失败，请稍后重试。");
    } finally {
      busyRef.current = false;
      setBusy("");
    }
  }, []);

  const loadProject = useCallback(async (raw: string) => {
    const id = raw.trim();
    if (!id) throw new Error("请输入项目 ID。");
    setWritingGuide(null);
    const data = await request<{ terms: Term[] }>(`${API}/${encodeURIComponent(id)}/terms`);
    setProjectInput(id);
    setLoadedProject(id);
    setTerms(data.terms || []);
    const guide = await request<WritingGuide>(`/companion/writing/${encodeURIComponent(id)}/guide`);
    setWritingGuide(guide);
    setResults([]);
    setSearched(false);
    setDetail(null);
    setClassification(null);
    setDuplicates([]);
    setDuplicatesChecked(false);
    setImportFile(null);
    setImportSummary(null);
    if (importInput.current) importInput.current.value = "";
    const url = new URL(window.location.href);
    url.searchParams.set("page", "library");
    url.searchParams.set("project", id);
    window.history.replaceState({}, "", url);
  }, []);

  useEffect(() => {
    if (initialProject) void perform("加载项目中…", () => loadProject(initialProject));
    // 仅首次进入自动加载；后续项目切换由明确的“加载项目”动作触发。
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const search = async (event?: FormEvent) => {
    event?.preventDefault();
    if (!projectPath || !query.trim()) return;
    const q = query.trim();
    await perform("检索中…", async () => {
      setResults([]);
      const params = new URLSearchParams({ query: q, limit: "10" });
      const data = await request<{ results: SearchResult[] }>(`${projectPath}/${fulltext ? "fulltext" : "search"}?${params}`);
      setResults(data.results || []);
      setSearched(true);
    });
  };

  const openPaper = async (paperId: string) => {
    if (!projectPath) return;
    await perform("读取论文中…", async () => {
      const encoded = encodeURIComponent(paperId);
      const [paperData, annotationData] = await Promise.all([
        request<Paper>(`${projectPath}/paper/${encoded}`),
        request<{ annotations: Annotation[] }>(`${projectPath}/annotations?paper_id=${encoded}`),
      ]);
      setDetail({ ...paperData, annotations: annotationData.annotations || paperData.annotations || [] });
      setClassification(null);
      setMetricValue("");
    });
  };

  const classify = async () => {
    if (!detail || !projectPath) return;
    await perform("离线分类中…", async () => {
      setClassification(null);
      const data = await request<{ classification: Record<string, unknown> }>(
        `${projectPath}/paper/${encodeURIComponent(detail.id)}/classify`,
        { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ use_llm: false }) },
      );
      setClassification(data.classification || {});
    });
  };

  const saveMetric = async (event: FormEvent) => {
    event.preventDefault();
    if (!detail || !projectPath || !metricValue.trim()) return;
    const value = metricValue.trim();
    await perform("保存指标中…", async () => {
      const data = await request<{ paper: Paper }>(`${projectPath}/paper/${encodeURIComponent(detail.id)}/metadata`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_metrics: { [metricKey]: value } }),
      });
      setDetail(previous => previous && previous.id === detail.id ? data.paper : previous);
      setMetricValue("");
      setNotice("用户指标已保存，并标记为自填·非权威。");
    });
  };

  const addTerm = async (event: FormEvent) => {
    event.preventDefault();
    if (!projectPath || !termDraft.term.trim()) return;
    const body = {
      term: termDraft.term.trim(), translation: termDraft.translation.trim(),
      definition: termDraft.definition.trim(), paper_id: termDraft.paper_id.trim() || null,
    };
    await perform("新增术语中…", async () => {
      await request<Term>(`${projectPath}/terms`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
      const data = await request<{ terms: Term[] }>(`${projectPath}/terms`);
      setTerms(data.terms || []);
      setTermDraft({ term: "", translation: "", definition: "", paper_id: "" });
      setNotice("术语已保存。");
    });
  };

  const findDuplicates = async () => {
    if (!projectPath) return;
    const value = Number(threshold);
    if (!Number.isFinite(value) || value < 0 || value > 1) {
      setError("查重阈值必须在 0 到 1 之间。");
      return;
    }
    await perform("近似查重中…", async () => {
      setDuplicates([]);
      const data = await request<{ pairs: DuplicatePair[] }>(`${projectPath}/duplicates?threshold=${encodeURIComponent(String(value))}`);
      setDuplicates(data.pairs || []);
      setDuplicatesChecked(true);
    });
  };

  const exportLibrary = async () => {
    if (!projectPath || !loadedProject) return;
    await perform("导出中…", async () => {
      await downloadResponse(await fetch(`${projectPath}/export`), `library-${loadedProject}.zip`);
      setNotice("整库 ZIP 已导出。");
    });
  };

  const exportOpen = async (format: "markdown" | "xmind") => {
    if (!loadedProject) return;
    await perform("导出中…", async () => {
      const response = await fetch(`/companion/exports/${encodeURIComponent(loadedProject)}/literature?format=${format}`);
      await downloadResponse(response, `yanban-literature-${loadedProject}.${format === "xmind" ? "xmind" : "md"}`);
      setNotice(format === "xmind" ? "XMind 文献图已导出。" : "Markdown 文献大纲已导出。");
    });
  };

  const exportWriting = async (format: "markdown" | "latex") => {
    if (!loadedProject) return;
    await perform("导出中…", async () => {
      const response = await fetch(`/companion/exports/${encodeURIComponent(loadedProject)}/writing?format=${format}`);
      await downloadResponse(response, `yanban-${format === "latex" ? "evidence" : "writing"}-${loadedProject}.${format === "latex" ? "tex" : "md"}`);
      setNotice(format === "latex" ? "未编译 LaTeX 证据表已导出。" : "Markdown 写作工作稿已导出。");
    });
  };

  const importLibrary = async () => {
    if (!projectPath || !importFile) return;
    const file = importFile;
    await perform("替换导入中…", async () => {
      const response = await fetch(`${projectPath}/import`, { method: "POST", body: file });
      if (!response.ok) throw new Error(`导入失败：HTTP ${response.status}`);
      const data = await response.json() as { summary: ImportSummary };
      setImportSummary(data.summary || {});
      setImportFile(null);
      if (importInput.current) importInput.current.value = "";
      const termData = await request<{ terms: Term[] }>(`${projectPath}/terms`);
      setTerms(termData.terms || []);
      setResults([]);
      setSearched(false);
      setDetail(null);
      setClassification(null);
      setDuplicates([]);
      setDuplicatesChecked(false);
      setNotice("文献库已按确认范围替换；项目对话、事件和笔记保留。");
    });
  };

  const clearImport = () => {
    setImportFile(null);
    setImportSummary(null);
    if (importInput.current) importInput.current.value = "";
  };

  return (
    <div id="library-root" className="min-h-screen w-full min-w-0 max-w-full overflow-x-hidden bg-gray-50 text-gray-900">
      <header className="border-b border-gray-100 bg-white px-3 py-4 sm:px-5">
        <div className="mx-auto w-full max-w-5xl">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-[18px] font-bold text-gray-900">文献库</h1>
            <span className="label-caps text-gray-500">项目证据 · 元数据 · 全文 · 术语 · 备份</span>
            {busy && <span role="status" className="text-[11.5px] text-primary-700">{busy}</span>}
          </div>
          <form className="mt-3 flex flex-col gap-2 sm:flex-row" onSubmit={event => {
            event.preventDefault();
            void perform("加载项目中…", () => loadProject(projectInput));
          }}>
            <label className="min-w-0 flex-1 text-[11.5px] text-gray-500">
              项目 ID
              <input value={projectInput} onChange={event => setProjectInput(event.target.value)} placeholder="输入 12 位项目 ID"
                className={`${INPUT} mt-1 w-full`} />
            </label>
            <button type="submit" disabled={disabled || !projectInput.trim()} className={`${BUTTON} sm:mt-[19px]`}>加载项目</button>
          </form>
          <p className="mt-1 break-all text-[11px] text-gray-500">
            {loadedProject ? `当前项目：${loadedProject}` : "将从 ?project= 或最近研究自动加载，也可手动输入项目 ID。"}
          </p>
        </div>
      </header>

      <main className="mx-auto w-full min-w-0 max-w-5xl space-y-4 p-3 sm:p-5">
        {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-[12.5px] text-rose-700">{error}</div>}
        {notice && <div role="status" className="rounded-lg border border-primary-100 bg-primary-50 px-3 py-2 text-[12.5px] text-primary-700">{notice}</div>}

        <Section title="项目文献搜索" description="检索论文元数据、批注与术语；全文模式额外检索已缓存 PDF，并返回页码与章节。">
          <form className="flex min-w-0 flex-col gap-2 sm:flex-row" onSubmit={search}>
            <input aria-label="项目文献搜索" value={query} onChange={event => setQuery(event.target.value)} placeholder="输入关键词，如 shared plan"
              className={`${INPUT} min-w-0 flex-1`} />
            <button type="submit" disabled={disabled || !loadedProject || !query.trim()} className={BUTTON}>搜索</button>
          </form>
          <label className="mt-2 flex min-h-[24px] min-w-0 items-center gap-2 text-[12px] text-gray-600">
            <input type="checkbox" checked={fulltext} onChange={event => setFulltext(event.target.checked)} disabled={disabled} />
            全文检索
          </label>
          <div data-testid="library-search-results" className="mt-3 min-w-0 space-y-2">
            {results.map((result, index) => (
              <article key={`${result.evidence_type}-${result.paper_id}-${index}`} className="min-w-0 rounded-lg border border-gray-100 bg-gray-50 p-3">
                <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                  <span className="rounded bg-primary-50 px-1.5 py-0.5 text-primary-700">{RESULT_LABELS[result.evidence_type || ""] || result.evidence_type || "结果"}</span>
                  {result.field && <span className="text-gray-500">{result.field}</span>}
                  {typeof result.page === "number" && <span className="text-gray-500"><span>第 {result.page} 页</span>{result.section ? ` · ${result.section}` : ""}</span>}
                </div>
                <p className="mt-1 break-words text-[12.5px] leading-5 text-gray-700">{result.snippet || result.evidence || result.title || "无摘要"}</p>
                {result.term && <p className="mt-1 break-words text-[11.5px] text-gray-500">{result.term.term}{result.term.translation ? ` · ${result.term.translation}` : ""}</p>}
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  {result.title && <span className="min-w-0 break-all text-[11.5px] text-gray-600">{result.title}</span>}
                  {result.paper_id && <span className="break-all font-mono text-[10.5px] text-gray-400">{result.paper_id}</span>}
                  {result.paper_id && result.evidence_type === "paper" && (
                    <button type="button" disabled={disabled} onClick={() => void openPaper(result.paper_id!)} className={`${SECONDARY} ml-auto`}>查看论文详情</button>
                  )}
                </div>
              </article>
            ))}
            {!results.length && <p className="text-[12px] text-gray-500">{searched ? "没有匹配结果。" : "输入关键词开始检索。"}</p>}
          </div>
        </Section>

        {detail && (
          <Section title="论文详情" description="指标未知时保留缺失状态，不用 0 代替；来源、获取时间、状态与权威性分别展示。">
            <div data-testid="library-paper-detail" className="min-w-0">
              <h3 className="break-words text-[15px] font-semibold text-gray-800">{detail.title}</h3>
              <p className="mt-1 break-words text-[11.5px] text-gray-500">
                {[detail.year, ...(detail.authors || [])].filter(Boolean).join(" · ") || "作者与年份未知"} · ID {detail.id}
              </p>
              {detail.abstract && <p className="mt-2 whitespace-pre-wrap break-words text-[12.5px] leading-5 text-gray-600">{detail.abstract}</p>}
              <div className="mt-3 grid min-w-0 gap-2 sm:grid-cols-2 xl:grid-cols-3">
                {Object.entries(detail.metrics || {}).map(([key, metric]) => {
                  const unknown = metric.value == null || metric.value === "" || metric.status === "unknown" || !metric.source || metric.source === "unavailable";
                  const sourceMissing = !metric.source || metric.source === "unavailable";
                  return (
                    <div key={key} data-testid={`metric-${key}`} className="min-w-0 rounded-lg border border-gray-100 bg-gray-50 p-2.5">
                      <div className="text-[11px] text-gray-500">{METRIC_LABELS[key] || key}</div>
                      <div className="mt-0.5 break-all text-[13px] font-semibold text-gray-800">{unknown ? "未知·来源缺失" : displayValue(metric.value)}</div>
                      <dl className="mt-1 space-y-0.5 text-[10.5px] leading-4 text-gray-500">
                        <div className="break-all">来源：{sourceMissing ? "未知·来源缺失" : metric.source}</div>
                        <div className="break-all">获取时间：{metric.retrieved_at || "未知·来源缺失"}</div>
                        <div className="break-all">状态：{metric.status || "未知·来源缺失"}</div>
                        <div className="break-all">权威性：{metric.authority === "non_authoritative" || metric.source === "user" ? "自填·非权威" : metric.authority || "未标注"}</div>
                      </dl>
                    </div>
                  );
                })}
              </div>

              <div className="mt-3 rounded-lg border border-gray-100 p-3">
                <div className="flex flex-wrap items-center gap-2">
                  <h4 className="text-[12.5px] font-medium text-gray-700">分类</h4>
                  <button type="button" disabled={disabled} onClick={() => void classify()} className={SECONDARY}>离线分类（不调用模型）</button>
                </div>
                {classification ? (
                  <dl data-testid="library-classification" className="mt-2 grid gap-1 text-[11.5px] sm:grid-cols-2">
                    {Object.entries(classification).map(([key, value]) => (
                      <div key={key} className="min-w-0 break-all"><dt className="inline text-gray-500">{key}：</dt><dd className="inline text-gray-700">{displayValue(value)}</dd></div>
                    ))}
                  </dl>
                ) : <p className="mt-1 text-[11.5px] text-gray-500">点击后仅使用本地规则分类，不调用真实模型。</p>}
              </div>

              <form className="mt-3 rounded-lg border border-amber-100 bg-amber-50/50 p-3" onSubmit={saveMetric}>
                <h4 className="text-[12.5px] font-medium text-gray-700">补充用户指标 · 自填·非权威</h4>
                <p className="mt-0.5 text-[11px] leading-4 text-gray-500">仅记录你提供的补充值，不冒充权威来源，也不覆盖已有权威指标。</p>
                <div className="mt-2 flex flex-col gap-2 sm:flex-row">
                  <select aria-label="指标字段" value={metricKey} onChange={event => setMetricKey(event.target.value)} className={`${INPUT} sm:w-36`}>
                    {Object.entries(METRIC_LABELS).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
                  </select>
                  <input aria-label={`补充${METRIC_LABELS[metricKey]}`} value={metricValue} onChange={event => setMetricValue(event.target.value)}
                    placeholder="填写补充值" className={`${INPUT} flex-1`} />
                  <button type="submit" disabled={disabled || !metricValue.trim()} className={BUTTON}>保存用户指标</button>
                </div>
              </form>

              <div className="mt-3">
                <h4 className="text-[12.5px] font-medium text-gray-700">批注 · {(detail.annotations || []).length}</h4>
                <div className="mt-2 space-y-2">
                  {(detail.annotations || []).map(annotation => (
                    <div key={annotation.id} className="min-w-0 rounded-lg border border-gray-100 bg-gray-50 p-2.5">
                      <div className="flex flex-wrap items-center gap-2 text-[10.5px] text-gray-500">
                        <span>{annotation.kind || "批注"}</span>
                        {annotation.stale && <span className="text-amber-700">原文已变 · 锚失效</span>}
                        <span className="break-all">{annotation.created_at || "时间未知"}</span>
                      </div>
                      <p className="mt-1 whitespace-pre-wrap break-words text-[12px] leading-5 text-gray-700">{annotation.note || "批注内容为空"}</p>
                    </div>
                  ))}
                  {!(detail.annotations || []).length && <p className="text-[11.5px] text-gray-500">这篇论文还没有批注。</p>}
                </div>
              </div>
            </div>
          </Section>
        )}

        <Section title="近似查重" description="按稳定身份、规范化标题或缓存全文 5-shingle 相似度提示可能重复的论文；结果仅供人工核对。">
          <form className="flex flex-col gap-2 sm:flex-row sm:items-end" onSubmit={event => { event.preventDefault(); void findDuplicates(); }}>
            <label className="text-[11.5px] text-gray-500">
              查重阈值（0–1）
              <input aria-label="查重阈值" type="number" min="0" max="1" step="0.01" value={threshold} onChange={event => setThreshold(event.target.value)}
                className={`${INPUT} mt-1 w-full sm:w-32`} />
            </label>
            <button type="submit" disabled={disabled || !loadedProject} className={BUTTON}>开始查重</button>
          </form>
          <div data-testid="library-duplicates" className="mt-3 min-w-0 space-y-2">
            {duplicates.map((pair, index) => (
              <div key={`${pair.a_paper_id}-${pair.b_paper_id}-${index}`} className="min-w-0 rounded-lg border border-gray-100 bg-gray-50 p-2.5 text-[12px]">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-gray-800">{Number.isFinite(pair.score) ? `${(pair.score * 100).toFixed(0)}%` : "未知·来源缺失"}</span>
                  <span className="text-gray-500">依据：{pair.basis || "未知"}</span>
                </div>
                <p className="mt-1 break-all font-mono text-[10.5px] leading-4 text-gray-600">{pair.a_paper_id} ↔ {pair.b_paper_id}</p>
              </div>
            ))}
            {!duplicates.length && <p className="text-[11.5px] text-gray-500">{duplicatesChecked ? "当前阈值下未发现近似重复。" : "选择阈值后开始查重。"}</p>}
          </div>
        </Section>

        <Section title="术语新增" description="术语可关联到单篇论文；留空表示项目级术语。">
          <form className="grid min-w-0 gap-2 sm:grid-cols-2" onSubmit={addTerm}>
            <label className="text-[11.5px] text-gray-500">术语
              <input value={termDraft.term} onChange={event => setTermDraft({ ...termDraft, term: event.target.value })} className={`${INPUT} mt-1 w-full`} />
            </label>
            <label className="text-[11.5px] text-gray-500">译文
              <input value={termDraft.translation} onChange={event => setTermDraft({ ...termDraft, translation: event.target.value })} className={`${INPUT} mt-1 w-full`} />
            </label>
            <label className="text-[11.5px] text-gray-500">释义
              <input value={termDraft.definition} onChange={event => setTermDraft({ ...termDraft, definition: event.target.value })} className={`${INPUT} mt-1 w-full`} />
            </label>
            <label className="text-[11.5px] text-gray-500">关联论文 ID（可选）
              <input value={termDraft.paper_id} onChange={event => setTermDraft({ ...termDraft, paper_id: event.target.value })} className={`${INPUT} mt-1 w-full break-all`} />
            </label>
            <button type="submit" disabled={disabled || !loadedProject || !termDraft.term.trim()} className={`${BUTTON} sm:col-span-2`}>新增术语</button>
          </form>
          <div data-testid="library-terms" className="mt-3 min-w-0 space-y-2">
            {terms.map(term => (
              <div key={term.id} className="min-w-0 rounded-lg border border-gray-100 bg-gray-50 p-2.5">
                <div className="break-words text-[12.5px] font-medium text-gray-800"><span>{term.term}</span>{term.translation ? ` · ${term.translation}` : ""}</div>
                {term.definition && <p className="mt-0.5 whitespace-pre-wrap break-words text-[11.5px] text-gray-600">{term.definition}</p>}
                <p className="mt-1 break-all text-[10.5px] text-gray-400">{term.paper_id ? `关联论文：${term.paper_id}` : "项目级术语"}</p>
              </div>
            ))}
            {!terms.length && <p className="text-[11.5px] text-gray-500">该项目还没有术语。</p>}
          </div>
        </Section>

        <Section title="写作桥接" description="摘要级证据到人工写作：六步导航、工作稿与未编译 LaTeX 证据表；不自动生成综述正文。">
          {writingGuide ? (
            <div data-testid="library-writing-guide" className="min-w-0 space-y-2">
              <p className="text-[12px] text-gray-600">
                论文 {writingGuide.counts.papers} · 含摘要 {writingGuide.counts.abstracts} · 比较 {writingGuide.counts.compared} · 已核验 {writingGuide.counts.verified} 格 · 未知 {writingGuide.counts.unknown} 格
              </p>
              <ol className="space-y-1.5">
                {writingGuide.steps.map(step => (
                  <li key={step.id} className="rounded-lg border border-gray-100 bg-gray-50 px-2.5 py-2">
                    <div className="flex flex-wrap items-center gap-2 text-[12.5px] font-medium text-gray-800">
                      <span>{step.title}</span>
                      <span className={step.status === "ready" ? "rounded bg-emerald-50 px-1.5 py-0.5 text-[10.5px] text-emerald-700"
                        : step.status === "human" ? "rounded bg-primary-50 px-1.5 py-0.5 text-[10.5px] text-primary-700"
                          : "rounded bg-amber-50 px-1.5 py-0.5 text-[10.5px] text-amber-700"}>
                        {step.status === "ready" ? "已就绪" : step.status === "human" ? "人工负责" : "待补全"}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11.5px] leading-5 text-gray-600">{step.detail}</p>
                  </li>
                ))}
              </ol>
              <div className="flex flex-wrap gap-2">
                <button type="button" disabled={disabled || !loadedProject} onClick={() => void exportWriting("markdown")} className={BUTTON}>导出写作工作稿 MD</button>
                <button type="button" disabled={disabled || !loadedProject} onClick={() => void exportWriting("latex")} className={SECONDARY}>导出 LaTeX 证据表</button>
              </div>
            </div>
          ) : <p className="text-[11.5px] text-gray-500">加载项目后显示写作导航。</p>}
        </Section>

        <Section title="整库导出 / 导入" description="ZIP 包含项目文献、批注、翻译、术语与已缓存 PDF；导入会替换这些内容。">
          <div className="flex flex-wrap gap-2">
            <button type="button" disabled={disabled || !loadedProject} onClick={() => void exportLibrary()} className={BUTTON}>导出整库 ZIP</button>
            <button type="button" disabled={disabled || !loadedProject} onClick={() => void exportOpen("markdown")} className={SECONDARY}>导出文献大纲 MD</button>
            <button type="button" disabled={disabled || !loadedProject} onClick={() => void exportOpen("xmind")} className={SECONDARY}>导出 XMind</button>
            <input ref={importInput} id="library-import-file" aria-label="选择文献库 ZIP" type="file" accept=".zip,application/zip" disabled={disabled}
              onChange={event => { setImportFile(event.target.files?.[0] || null); setImportSummary(null); }}
              className="block w-full min-w-0 max-w-full text-[11.5px] text-gray-500 file:mr-3 file:min-h-9 file:rounded-lg file:border file:border-gray-200 file:bg-white file:px-3 file:py-1.5 file:text-[12.5px] file:text-gray-600 disabled:opacity-40 sm:w-auto" />
            {importFile && <span className="min-w-0 break-all py-2 text-[11.5px] text-gray-500">{importFile.name}</span>}
          </div>
          {importFile && (
            <div data-testid="library-import-warning" className="mt-3 rounded-lg border border-rose-200 bg-rose-50 p-3">
              <p className="text-[12.5px] font-medium leading-5 text-rose-800">导入确认</p>
              <p className="mt-1 text-[12px] leading-5 text-rose-700">将替换该项目文献、批注、翻译、术语与缓存PDF；项目对话/事件/笔记保留</p>
              <div className="mt-2 flex flex-wrap gap-2">
                <button type="button" disabled={disabled} onClick={() => void importLibrary()} className="min-h-9 rounded-lg bg-rose-600 px-3 py-1.5 text-[12.5px] font-medium text-white hover:bg-rose-700 disabled:opacity-40">确认替换并导入</button>
                <button type="button" disabled={disabled} onClick={clearImport} className={SECONDARY}>取消</button>
              </div>
            </div>
          )}
          {importSummary && (
            <div data-testid="library-import-summary" className="mt-3 rounded-lg border border-emerald-100 bg-emerald-50 p-3 text-[12px] text-emerald-800">
              导入完成：论文 {importSummary.papers ?? 0} · 批注 {importSummary.annotations ?? 0} · 翻译 {importSummary.translations ?? 0} · 术语 {importSummary.terms ?? 0} · 缓存 PDF {importSummary.source_pdfs ?? 0}
            </div>
          )}
        </Section>
      </main>
    </div>
  );
}
