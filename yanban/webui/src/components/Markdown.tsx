import { useMemo } from "react";
import { marked } from "marked";

// Markdown 报告渲染（复刻旧 ui.html 的 marked.parse 能力；同步渲染 + sanitize 关闭
// ——报告内容由本系统 Partner 产出，非任意用户输入，与旧 UI 威胁模型一致）
marked.setOptions({ async: false, gfm: true, breaks: false });

export default function Markdown({ text }: { text: string }) {
  const html = useMemo(() => marked.parse(text) as string, [text]);
  return (
    <div
      className="report-prose text-[14.5px] leading-7 text-gray-800"
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
