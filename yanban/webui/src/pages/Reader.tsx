import { useCallback, useEffect, useMemo, useState } from "react";

type Block = { id: string; section: string; text: string; sentences: string[]; sha: string };
type Sentence = { idx: number; text: string; translation: string | null; cached: boolean };
type Annotation = {
  id: number; block_id: string; sentence_idx: number; kind: string; note: string;
  anchor_sha: string; stale: boolean; created_at: string;
};

const KINDS = [
  { key: "view", label: "观点", color: "#2563eb" },
  { key: "method", label: "方法", color: "#059669" },
  { key: "data", label: "数据", color: "#d97706" },
  { key: "question", label: "疑问", color: "#e11d48" },
] as const;

const SECTION_LABEL: Record<string, string> = {
  abstract: "摘要", introduction: "引言", related_work: "相关工作", method: "方法",
  experiments: "实验", discussion: "讨论", conclusion: "结论", references: "参考文献",
};

async function json<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(url, init);
  if (!r.ok) {
    let detail = `HTTP ${r.status}`;
    try { detail = (await r.json()).detail || detail; } catch { /* keep status */ }
    throw new Error(detail);
  }
  return (await r.json()) as T;
}

export default function Reader() {
  const query = useMemo(() => new URLSearchParams(window.location.search), []);
  const [project, setProject] = useState(query.get("project") || "");
  const [file, setFile] = useState(query.get("file") || "");
  const [loaded, setLoaded] = useState<{ project: string; file: string } | null>(null);
  const [blocks, setBlocks] = useState<Block[]>([]);
  const [annotations, setAnnotations] = useState<Annotation[]>([]);
  const [translations, setTranslations] = useState<Record<string, Sentence[]>>({});
  const [view, setView] = useState<"orig" | "zh" | "both">("both");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [focus, setFocus] = useState<string | null>(null);
  const [draft, setDraft] = useState<{ block: Block; idx: number } | null>(null);
  const [kind, setKind] = useState<string>("view");
  const [note, setNote] = useState("");
  const paperApi = useCallback((target: { project: string; file: string }, suffix = "") =>
    `/companion/paper/${encodeURIComponent(target.project)}/${encodeURIComponent(target.file)}${suffix}`, []);

  const refreshAnnotations = useCallback(async (target: { project: string; file: string }) => {
    const d = await json<{ annotations: Annotation[] }>(paperApi(target, "/annotations"));
    setAnnotations(d.annotations);
  }, [paperApi]);

  const load = useCallback(async (target: { project: string; file: string }) => {
    setBusy(true); setError("");
    try {
      const d = await json<{ blocks: Block[] }>(paperApi(target, "/blocks"));
      setBlocks(d.blocks);
      setLoaded(target);
      setTranslations({});
      await refreshAnnotations(target);
      const u = new URL(window.location.href);
      u.searchParams.set("page", "reader");
      u.searchParams.set("project", target.project);
      u.searchParams.set("file", target.file);
      window.history.replaceState({}, "", u);
    } catch (e) {
      setError((e as Error).message);
    } finally { setBusy(false); }
  }, [paperApi, refreshAnnotations]);

  useEffect(() => {
    if (project && file) void load({ project, file });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const translateAll = useCallback(async () => {
    if (!loaded) return;
    setBusy(true); setError("");
    try {
      for (const block of blocks) {
        const d = await json<{ sentences: Sentence[] }>(paperApi(loaded, "/translate-block"),
          { method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ block_id: block.id, lang: "zh" }) });
        setTranslations(prev => ({ ...prev, [block.id]: d.sentences }));
      }
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }, [blocks, loaded, paperApi]);

  useEffect(() => {
    if (view !== "orig" && loaded && blocks.length && Object.keys(translations).length === 0) void translateAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view, loaded]);

  const submitAnnotation = async () => {
    if (!loaded || !draft) return;
    setBusy(true); setError("");
    try {
      await json(paperApi(loaded, "/annotations"), {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ block_id: draft.block.id, sentence_idx: draft.idx, kind,
                               note, anchor_sha: draft.block.sha }),
      });
      setNote(""); setDraft(null);
      await refreshAnnotations(loaded);
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  };

  const removeAnnotation = async (id: number) => {
    if (!loaded) return;
    await json(paperApi(loaded, `/annotations/${id}`), { method: "DELETE" });
    await refreshAnnotations(loaded);
  };

  const jump = (a: Annotation) => {
    setFocus(`${a.block_id}:${a.sentence_idx}`);
    document.getElementById(`s-${a.block_id}-${a.sentence_idx}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  };

  return (
    <div id="reader-root" className="flex min-h-screen max-w-full flex-col overflow-x-hidden bg-gray-50 text-gray-900">
      <header className="flex flex-wrap items-center gap-3 border-b border-gray-100 bg-white px-5 py-3">
        <div className="text-[15px] font-bold">精读 · 块级解构</div>
        <div className="label-caps text-gray-500">原文 / 译文 / 对照 · 锚定批注</div>
        <div className="ml-auto flex items-center gap-1 rounded-lg border border-gray-200 p-0.5">
          {(["orig", "zh", "both"] as const).map(v => (
            <button key={v} onClick={() => setView(v)}
              className={`rounded-md px-2.5 py-1 text-[12.5px] ${view === v ? "bg-primary-600 text-white" : "text-gray-600 hover:bg-gray-50"}`}>
              {v === "orig" ? "原文" : v === "zh" ? "译文" : "对照"}
            </button>
          ))}
        </div>
      </header>

      {!loaded && (
        <div className="mx-auto mt-10 w-full max-w-md rounded-xl border border-gray-100 bg-white p-5">
          <div className="mb-3 text-[13.5px] text-gray-600">输入项目 ID 与已缓存 PDF 文件名开始精读（也可从任务记录的论文卡进入）。</div>
          <input value={project} onChange={e => setProject(e.target.value)} placeholder="project id"
            className="mb-2 w-full rounded-lg border border-gray-200 px-3 py-2 text-[13px]" />
          <input value={file} onChange={e => setFile(e.target.value)} placeholder="paper.pdf"
            className="mb-3 w-full rounded-lg border border-gray-200 px-3 py-2 text-[13px]" />
          <button disabled={busy || !project || !file} onClick={() => void load({ project, file })}
            className="w-full rounded-lg bg-primary-600 py-2 text-[13.5px] font-semibold text-white disabled:opacity-50">
            {busy ? "解析中…" : "加载块树"}
          </button>
        </div>
      )}

      {error && <div className="mx-5 mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-[12.5px] text-rose-700">{error}</div>}

      {loaded && (
        <div className="flex w-full max-w-full min-h-0 flex-1 flex-col gap-4 p-4 lg:flex-row">
          <article id="reader-article" className="w-full min-w-0 max-w-full flex-1 space-y-5 overflow-y-auto rounded-xl border border-gray-100 bg-white p-5">
            {blocks.length === 0 && (
              <div className="text-[13px] text-gray-500">结构化全文不可用：该 PDF 未解析出章节。可回退到证据抽屉的页边界原文。</div>
            )}
            {blocks.map(block => (
              <section key={block.id}>
                <div className="label-caps mb-2 text-primary-700">{SECTION_LABEL[block.section] || block.section}</div>
                <div className="space-y-2">
                  {block.sentences.map((sentence, idx) => {
                    const tr = translations[block.id]?.[idx];
                    const key = `${block.id}:${idx}`;
                    return (
                      <div key={idx} id={`s-${block.id}-${idx}`}
                        role="button" tabIndex={0}
                        aria-label={`为${SECTION_LABEL[block.section] || block.section}第 ${idx + 1} 句添加批注`}
                        onClick={() => setDraft({ block, idx })}
                        onKeyDown={event => {
                          if (event.key === "Enter" || event.key === " ") {
                            event.preventDefault();
                            setDraft({ block, idx });
                          }
                        }}
                        className={`cursor-pointer rounded-md px-2 py-1 transition-colors hover:bg-primary-50 ${focus === key ? "bg-primary-50 ring-1 ring-primary-300" : ""}`}>
                        {view !== "zh" && <p className="break-words text-[13.5px] leading-[1.75]">{sentence}</p>}
                        {view !== "orig" && (
                          <p className="mt-0.5 break-words text-[12.5px] leading-[1.7] text-gray-500">
                            {tr?.translation ?? (busy ? "译读中…" : "译文未知（未翻译）")}
                          </p>
                        )}
                      </div>
                    );
                  })}
                </div>
              </section>
            ))}
          </article>

          <aside className="w-full max-w-full shrink-0 space-y-3 lg:w-80">
            <div className="rounded-xl border border-gray-100 bg-white p-3">
              <div className="label-caps mb-2 text-gray-500">页边批注 · {annotations.length}</div>
              <div className="space-y-2">
                {annotations.length === 0 && <div className="text-[12.5px] text-gray-500">点击原文句即可锚定一条批注。</div>}
                {annotations.map(a => {
                  const meta = KINDS.find(k => k.key === a.kind);
                  return (
                    <div key={a.id} className="rounded-lg border border-gray-100 bg-gray-50 p-2"
                      style={{ borderLeft: `3px solid ${meta?.color || "#6b7280"}` }}>
                      <div className="flex items-center gap-2">
                        <button onClick={() => jump(a)} className="text-[11px] font-semibold" style={{ color: meta?.color }}>
                          {meta?.label || a.kind}
                        </button>
                        {a.stale && <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10.5px] text-amber-700">原文已变 · 锚失效</span>}
                        <button onClick={() => void removeAnnotation(a.id)} className="ml-auto text-[11px] text-gray-400 hover:text-rose-600">删除</button>
                      </div>
                      <button onClick={() => jump(a)} className="mt-1 block w-full text-left text-[12.5px] leading-[1.6] text-gray-700">
                        {a.note}
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>

            {draft && (
              <div className="rounded-xl border border-gray-100 bg-white p-3">
                <div className="label-caps mb-2 text-gray-500">
                  锚定 · {SECTION_LABEL[draft.block.section] || draft.block.section} · 句 {draft.idx + 1}
                </div>
                <div className="mb-2 line-clamp-2 rounded bg-gray-50 px-2 py-1 text-[12px] text-gray-600">
                  {draft.block.sentences[draft.idx]}
                </div>
                <div className="mb-2 flex gap-1">
                  {KINDS.map(k => (
                    <button key={k.key} onClick={() => setKind(k.key)}
                      className={`rounded-md px-2 py-1 text-[11.5px] ${kind === k.key ? "text-white" : "text-gray-600 hover:bg-gray-50"}`}
                      style={kind === k.key ? { background: k.color } : undefined}>
                      {k.label}
                    </button>
                  ))}
                </div>
                <textarea value={note} onChange={e => setNote(e.target.value)} rows={3}
                  placeholder="写下你的观点 / 方法 / 数据 / 疑问（支持 Markdown）"
                  className="mb-2 w-full rounded-lg border border-gray-200 px-2 py-1.5 text-[12.5px]" />
                <div className="flex gap-2">
                  <button disabled={busy || !note.trim()} onClick={() => void submitAnnotation()}
                    className="flex-1 rounded-lg bg-primary-600 py-1.5 text-[12.5px] font-semibold text-white disabled:opacity-50">提交批注</button>
                  <button onClick={() => setDraft(null)} className="rounded-lg border border-gray-200 px-3 py-1.5 text-[12.5px] text-gray-600">取消</button>
                </div>
              </div>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}
