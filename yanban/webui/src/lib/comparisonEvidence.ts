export interface ComparisonRow {
  id: string;
  title: string;
  year?: number;
  doi?: string;
  cells: Record<string, string>;
  evidence?: Record<string, string>;
  evidence_sources?: Record<string, string>;
}

export interface ComparisonMatrix {
  columns: [string, string][];
  rows: ComparisonRow[];
  cached?: boolean;
  note?: string;
  fulltext_rows?: number;
}

interface Reference {
  id?: string;
  title: string;
  url?: string;
  doi?: string;
  abstract?: string;
  user_feedback?: string;
}

export function paperSource({ url, doi }: { url?: string; doi?: string }): string | null {
  const normalizedDoi = doi?.replace(/^https?:\/\/doi\.org\//iu, "");
  const doiUrl = normalizedDoi && /^10\.\d{4,9}\/\S+$/u.test(normalizedDoi)
    ? `https://doi.org/${encodeURI(normalizedDoi)}` : undefined;
  for (const value of [url, doiUrl]) {
    if (!value) continue;
    try {
      const parsed = new URL(value);
      if ((parsed.protocol === "https:" || parsed.protocol === "http:") && !parsed.username && !parsed.password) {
        return parsed.href;
      }
    } catch { /* 没有原文网址时保留标题及可核对的片段。 */ }
  }
  return null;
}

export function evidenceCell(row: ComparisonRow, key: string, paper?: Reference) {
  const value = row.cells[key]?.trim();
  const quote = row.evidence?.[key]?.trim();
  const origin = row.evidence_sources?.[key];
  if (!value || value === "未知" || !quote || !paper || paper.id !== row.id) return null;
  if (origin === "全文" || (origin === "摘要" && paper.abstract?.includes(quote))) {
    return { value, quote, origin };
  }
  return null;
}

function mdText(text: string): string {
  return text.replace(/[&<>]/gu, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[ch] ?? ch)
    .replace(/[\\`*_\[\]]/gu, "\\$&").replace(/\s+/gu, " ").trim();
}

export function comparisonMarkdown(matrix: ComparisonMatrix, topic: string, papers: Reference[], excluded: Reference[]) {
  const lines = [`# ${mdText(topic || "研究课题")} · 论文对比`, "", "研究工作台 · 当前比较与逐字出处", ""];
  for (const row of matrix.rows) {
    const paper = row.id ? papers.find(item => item.id === row.id) : undefined;
    const source = paperSource(paper ?? row);
    lines.push(`## ${mdText(row.title)}`, "");
    if (row.year) lines.push(`年份：${row.year}`, "");
    if (source) lines.push(`原文来源：<${source.replace(/[<>]/gu, ch => encodeURIComponent(ch))}>`, "");
    for (const [key, label] of matrix.columns) {
      const cell = evidenceCell(row, key, paper);
      lines.push(`- ${mdText(label)}：${cell ? mdText(cell.value) : "未知"}`);
      if (cell) lines.push(`  > ${cell.origin}原句：${mdText(cell.quote)}`);
    }
    lines.push("");
  }
  if (excluded.length) {
    lines.push("## 已排除的论文", "");
    for (const paper of excluded) {
      lines.push(`- ${mdText(paper.title)} · ${mdText(paper.user_feedback || "未记录理由")}`);
    }
  }
  return lines.join("\n") + "\n";
}
