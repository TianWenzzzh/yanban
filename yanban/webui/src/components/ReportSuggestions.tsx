import Markdown from "./Markdown";

export type ReportSuggestionEvent = {
  seq: number;
  type: "create" | "review" | "rollback";
  suggestion_id: string;
  target?: string;
  before?: string;
  after?: string;
  reason?: string;
  actor?: string;
  decision?: "accept" | "reject";
  reviewer?: string;
  comment?: string;
};

export type ReportSuggestionLedger = {
  version: 1;
  history: ReportSuggestionEvent[];
  content: string;
};

type SuggestionRow = {
  id: string;
  target: string;
  before: string;
  after: string;
  reason: string;
  status: "pending" | "accepted" | "rejected" | "rolled_back";
  reviewer: string;
  comment: string;
};

const STATUS_LABELS = {
  pending: "待审核",
  accepted: "已采纳",
  rejected: "已拒绝",
  rolled_back: "已回退",
};

function suggestionRows(ledger: ReportSuggestionLedger | null): SuggestionRow[] {
  const rows = new Map<string, SuggestionRow>();
  for (const event of ledger?.history || []) {
    if (event.type === "create") {
      rows.set(event.suggestion_id, {
        id: event.suggestion_id, target: event.target || "", before: event.before || "",
        after: event.after || "", reason: event.reason || "", status: "pending",
        reviewer: "", comment: "",
      });
      continue;
    }
    const row = rows.get(event.suggestion_id);
    if (!row) continue;
    if (event.type === "review" && row.status === "pending") {
      row.status = event.decision === "accept" ? "accepted" : "rejected";
      row.reviewer = event.reviewer || "";
      row.comment = event.comment || "";
    } else if (event.type === "rollback" && row.status === "accepted") {
      row.status = "rolled_back";
    }
  }
  return [...rows.values()].reverse();
}

function sectionExcerpt(body: string, target: string): string {
  const heading = `## ${target}`;
  const start = body.indexOf(heading);
  if (start < 0) return body.slice(0, 1600);
  const next = body.indexOf("\n## ", start + heading.length);
  return body.slice(start, next < 0 ? undefined : next).trim();
}

export default function ReportSuggestions({ ledger, busyId, onReview, onRollback, onRefresh }: {
  ledger: ReportSuggestionLedger | null;
  busyId: string;
  onReview: (id: string, decision: "accept" | "reject") => void;
  onRollback: (id: string) => void;
  onRefresh: () => void;
}) {
  const rows = suggestionRows(ledger);
  const pending = rows.filter(row => row.status === "pending");
  const reviewed = rows.filter(row => row.status !== "pending");

  return (
    <section data-testid="report-suggestions" className="mt-3 rounded-lg border border-gray-200 bg-gray-50 p-2.5" aria-label="报告修改建议与历史">
      <div className="flex flex-wrap items-center gap-2">
        <h4 className="text-[12.5px] font-semibold text-gray-700">修改建议与历史</h4>
        <span className="text-[11px] text-gray-500">原稿先保留，采纳或拒绝后才更新</span>
        <button type="button" onClick={onRefresh} disabled={!!busyId}
          className="ml-auto rounded-lg bg-white px-2 py-0.5 text-[11.5px] text-gray-600 hover:bg-gray-100 disabled:opacity-50">刷新建议历史</button>
      </div>
      {rows.length === 0 ? (
        <p className="mt-2 text-[11.5px] text-gray-500">还没有修改建议。生成改写建议后，可先核对前后文再采纳。</p>
      ) : null}
      {pending.map(row => (
        <article key={row.id} className="mt-2 rounded-lg border border-amber-200 bg-white p-2.5" data-suggestion-id={row.id}>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[11px] font-medium text-amber-700">{STATUS_LABELS[row.status]}</span>
            <span className="text-[12px] font-medium text-gray-700">{row.target}</span>
            <span className="text-[10.5px] text-gray-400">建议 {row.id}</span>
          </div>
          {row.reason && <p className="mt-1.5 text-[11.5px] text-gray-600">{row.reason}</p>}
          <details className="mt-2" open>
            <summary className="cursor-pointer text-[11.5px] font-medium text-primary-700">核对前后差异</summary>
            <div className="mt-2 grid gap-2 lg:grid-cols-2">
              <div className="rounded-lg bg-red-50 p-2">
                <div className="mb-1 text-[11px] font-medium text-red-700">修改前</div>
                <Markdown text={sectionExcerpt(row.before, row.target)} />
              </div>
              <div className="rounded-lg bg-emerald-50 p-2">
                <div className="mb-1 text-[11px] font-medium text-emerald-700">修改后预览</div>
                <Markdown text={sectionExcerpt(row.after, row.target)} />
              </div>
            </div>
          </details>
          <div className="mt-2 flex flex-wrap gap-2">
            <button type="button" onClick={() => onReview(row.id, "accept")} disabled={!!busyId}
              className="rounded-lg bg-primary-600 px-2.5 py-1 text-[11.5px] font-medium text-white hover:bg-primary-700 disabled:opacity-50">采纳建议</button>
            <button type="button" onClick={() => onReview(row.id, "reject")} disabled={!!busyId}
              className="rounded-lg bg-white px-2.5 py-1 text-[11.5px] text-gray-600 hover:bg-gray-100 disabled:opacity-50">拒绝建议</button>
          </div>
        </article>
      ))}
      {reviewed.length > 0 && (
        <div className="mt-2">
          <div className="text-[11px] font-medium text-gray-500">审核记录（只追加，不删除）</div>
          <ul className="mt-1 divide-y divide-gray-200">
            {reviewed.map(row => (
              <li key={row.id} className="flex flex-wrap items-center gap-2 py-1.5 text-[11.5px]">
                <span className={row.status === "rejected" ? "text-gray-500" : row.status === "accepted" ? "text-emerald-700" : "text-amber-700"}>
                  {STATUS_LABELS[row.status]}
                </span>
                <span className="font-medium text-gray-700">{row.target}</span>
                <span className="text-gray-400">{row.id}</span>
                {row.reviewer && <span className="text-gray-500">审核：{row.reviewer}</span>}
                {row.comment && <span className="text-gray-500">意见：{row.comment}</span>}
                {row.status === "accepted" && (
                  <button type="button" onClick={() => onRollback(row.id)} disabled={!!busyId}
                    className="ml-auto rounded-lg bg-white px-2 py-0.5 text-[11px] text-amber-700 hover:bg-amber-50 disabled:opacity-50">回退采纳</button>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
