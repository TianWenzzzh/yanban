import { useEffect, useRef } from "react";
import { downloadMarkdown } from "../lib/downloadMarkdown";
import { sampleCheckedOn, sampleLicense, sampleLimit, sampleMarkdown, samplePapers, sampleQuestion, sampleTitle } from "../lib/finalsSample";

export default function FinalsSample({ onBack }: { onBack: () => void }) {
  const headingRef = useRef<HTMLHeadingElement>(null);
  useEffect(() => { headingRef.current?.focus(); }, []);

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-6 sm:p-8">
      <div className="mx-auto max-w-5xl">
        <button type="button" className="btn-secondary mb-5" onClick={onBack}>返回科研工作台</button>
        <header className="rounded-2xl border border-primary-100 bg-white p-5 sm:p-7">
          <p className="text-xs font-semibold text-primary-700">离线示例 · {sampleCheckedOn} 核对</p>
          <h1 ref={headingRef} tabIndex={-1} className="mt-2 text-2xl font-bold leading-tight text-slate-900 sm:text-3xl">{sampleTitle}</h1>
          <p className="mt-3 max-w-prose text-sm leading-6 text-slate-700">{sampleQuestion}</p>
        </header>
        <section className="mt-5 grid gap-3 lg:grid-cols-2" aria-label="协作方法比较">
          {samplePapers.map(paper => (
            <article key={paper.id} className="min-w-0 rounded-2xl border border-slate-200 bg-white p-4 sm:p-5">
              <h2 className="text-lg font-semibold text-slate-900">{paper.name}</h2>
              <p className="mt-1 break-words text-sm text-slate-700">{paper.title}</p>
              <p className="mt-1 break-words text-xs leading-5 text-slate-600">{paper.authors}（2023）</p>
              <p className="mt-4 font-medium text-slate-900">{paper.finding}</p>
              <details className="mt-3 rounded-xl bg-slate-50 px-3 py-2">
                <summary className="cursor-pointer py-1 text-sm font-medium text-primary-700">展开摘要证据</summary>
                <blockquote lang="en" className="mt-2 border-l-2 border-primary-200 pl-3 text-sm leading-6 text-slate-800">{paper.quote}</blockquote>
              </details>
              <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-primary-700">
                <a href={paper.url} target="_blank" rel="noreferrer" className="inline-flex min-h-[24px] items-center underline underline-offset-4">查看论文原文 · arXiv:{paper.id}</a>
                <a href={sampleLicense} target="_blank" rel="noreferrer" className="inline-flex min-h-[24px] items-center underline underline-offset-4">CC BY 4.0</a>
              </div>
            </article>
          ))}
        </section>
        <section className="mt-4 rounded-2xl border border-slate-200 bg-white p-4 sm:p-5" aria-label="比较限制">
          <h2 className="font-semibold text-slate-900">同条件效果对比</h2>
          <p className="mt-1 text-sm text-slate-700"><strong>未知</strong>。{sampleLimit}</p>
          <button type="button" className="btn-primary mt-4" onClick={() => downloadMarkdown("yanban-aic-sample.md", sampleMarkdown())}>导出示例 Markdown</button>
        </section>
      </div>
    </div>
  );
}
