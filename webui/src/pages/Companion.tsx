import { useCallback, useEffect, useRef, useState } from "react";
import ToolsPanel from "./ToolsPanel";

// 研伴 2.0 认知层主界面（/companion）：对话主入口 + 论文卡片 + 反馈 + PDF Drawer
interface Intent {
  topic: string;
  research_stage: string;
  confidence: number;
  user_goal: string;
}
interface Paper {
  id?: string;
  title: string;
  year?: number;
  venue?: string;
  doi?: string;
  citation_count?: number;
  recommendation_reason?: string[];
  status?: string;
}
interface ChatResponse {
  project_id: string;
  state: string;
  reply: string;
  intent: Intent;
  papers?: Paper[];
  gaps?: string[];
}

const API = "/companion";

export default function Companion() {
  const [projectId, setProjectId] = useState<string | null>(null);
  const [messages, setMessages] = useState<{ role: string; text: string }[]>([]);
  const [intent, setIntent] = useState<Intent | null>(null);
  const [papers, setPapers] = useState<Paper[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [drawerPaper, setDrawerPaper] = useState<Paper | null>(null);
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [drawerQa, setDrawerQa] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);

  const send = useCallback(async () => {
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    setMessages(m => [...m, { role: "user", text }]);
    setBusy(true);
    try {
      const r = await fetch(`${API}/chat`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_text: text, project_id: projectId }),
      });
      const d = (await r.json()) as ChatResponse;
      setProjectId(d.project_id);
      setIntent(d.intent);
      setMessages(m => [...m, { role: "assistant", text: d.reply }]);
      if (d.papers?.length) setPapers(d.papers);
    } catch {
      setMessages(m => [...m, { role: "assistant", text: "网络异常，请稍后重试。" }]);
    } finally {
      setBusy(false);
    }
  }, [input, busy, projectId]);

  const openPdf = useCallback(async (p: Paper) => {
    setDrawerPaper(p);
    setPdfUrl(null);
    try {
      const r = await fetch(`${API}/paper/fetch-pdf`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_id: projectId, paper: p }),
      });
      if (r.ok) {
        const d = await r.json();
        setPdfUrl(d.pdf_url);
      } else {
        setPdfUrl("__none__");
      }
    } catch { setPdfUrl("__none__"); }
  }, [projectId]);

  const feedback = useCallback(async (p: Paper, status: string) => {
    if (!projectId) return;
    await fetch(`${API}/paper/feedback`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ project_id: projectId, paper: p, status, reason: "" }),
    });
    setPapers(ps => ps.map(x => (x.id === p.id ? { ...x, status } : x)));
  }, [projectId]);

  const drawerQaAsk = useCallback(async () => {
    if (!drawerPaper || !drawerQa.trim() || !pdfUrl) return;
    const filename = pdfUrl.split("/").pop() || "";
    const r = await fetch(`${API}/paper/${projectId}/qa`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: drawerQa, filename }),
    });
    if (r.ok) {
      const d = await r.json();
      setMessages(m => [...m, { role: "assistant", text: `[研伴·论文问答] ${d.answer}` }]);
      setDrawerQa("");
    }
  }, [drawerPaper, drawerQa, pdfUrl, projectId]);

  return (
    <div className="flex h-screen flex-1 overflow-hidden">
      {/* 主对话区 */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="border-b border-gray-100 bg-white px-6 py-3">
          <div className="text-[15px] font-semibold text-gray-800">研伴 · 认知层</div>
          {intent && (
            <div className="text-[11.5px] text-gray-400">
              主题：{intent.topic || "待明确"} · 阶段：{intent.research_stage} · 置信度 {(intent.confidence * 100).toFixed(0)}%
            </div>
          )}
        </header>
        <div className="flex-1 space-y-3 overflow-y-auto px-6 py-4">
          {messages.length === 0 && (
            <div className="mt-16 text-center text-[14px] text-gray-400">
              说说你想研究什么——哪怕只有一句模糊的想法也可以。
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-[14px] leading-6 ${
                m.role === "user" ? "bg-primary-600 text-white" : "bg-white text-gray-800 shadow-sm"}`}>
                {m.text}
              </div>
            </div>
          ))}
          {busy && <div className="text-[13px] text-gray-400">研伴思考中…</div>}
          <div ref={bottomRef} />
        </div>
        <div className="border-t border-gray-100 bg-white px-6 py-3">
          <div className="flex gap-2">
            <input
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === "Enter" && !e.shiftKey && send()}
              placeholder="说说你想研究什么…"
              className="h-11 flex-1 rounded-xl border border-gray-200 px-4 text-[14px] outline-none focus:border-primary-500 focus:ring-2 focus:ring-primary-100"
            />
            <button onClick={send} disabled={busy || !input.trim()}
              className="h-11 rounded-xl bg-primary-600 px-5 text-[14px] font-medium text-white hover:bg-primary-700 disabled:opacity-40">
              发送
            </button>
          </div>
        </div>
      </div>

      {/* 右栏：论文列表 + PDF Drawer */}
      <div className="flex w-[460px] shrink-0 flex-col overflow-hidden border-l border-gray-100 bg-gray-50/60">
        <div className="px-4 py-3 text-[13.5px] font-semibold text-gray-700">论文</div>
        <div className="flex-1 space-y-2.5 overflow-y-auto px-4 pb-4">
          {papers.map(p => (
            <div key={p.id || p.title} className="rounded-xl bg-white p-3.5 shadow-sm">
              <div className="text-[13.5px] font-medium leading-5 text-gray-800">{p.title}</div>
              <div className="mt-0.5 text-[11.5px] text-gray-400">
                {p.venue || "未知来源"}{p.year ? ` · ${p.year}` : ""}
                {p.citation_count != null ? ` · 被引 ${p.citation_count}` : ""}
              </div>
              {p.recommendation_reason && p.recommendation_reason.length > 0 && (
                <ul className="mt-1.5 space-y-0.5 text-[11.5px] text-gray-500">
                  {p.recommendation_reason.slice(0, 3).map((r, i) => <li key={i}>✓ {r}</li>)}
                </ul>
              )}
              <div className="mt-2 flex gap-1.5">
                <button onClick={() => openPdf(p)}
                  className="rounded-lg bg-primary-50 px-2.5 py-1 text-[11.5px] text-primary-700 hover:bg-primary-100">
                  阅读 PDF
                </button>
                <button onClick={() => feedback(p, "favorite")}
                  className="rounded-lg bg-gray-50 px-2.5 py-1 text-[11.5px] text-gray-600 hover:bg-gray-100">收藏</button>
                <button onClick={() => feedback(p, "rejected")}
                  className="rounded-lg bg-gray-50 px-2.5 py-1 text-[11.5px] text-gray-600 hover:bg-gray-100">不感兴趣</button>
              </div>
            </div>
          ))}
          {papers.length === 0 && (
            <div className="px-1 text-[12px] text-gray-400">检索产生的论文会显示在这里。</div>
          )}
          {projectId && <ToolsPanel projectId={projectId} />}
        </div>
      </div>

      {/* PDF Drawer（覆盖右栏） */}
      {drawerPaper && (
        <div className="absolute inset-y-0 right-0 z-20 flex w-[55%] flex-col border-l border-gray-200 bg-white shadow-2xl">
          <div className="flex items-center justify-between border-b border-gray-100 px-4 py-2.5">
            <div className="truncate text-[13px] font-medium text-gray-700">{drawerPaper.title}</div>
            <button onClick={() => setDrawerPaper(null)} className="text-[13px] text-gray-400 hover:text-gray-600">关闭 ✕</button>
          </div>
          {pdfUrl === "__none__" ? (
            <div className="flex flex-1 items-center justify-center text-[13px] text-gray-400">
              未找到可下载的合法 OA 全文（该论文仅题录可见）。
            </div>
          ) : pdfUrl ? (
            <div className="flex flex-1 flex-col overflow-hidden">
              <div className="flex items-center gap-2 border-b border-gray-100 px-3 py-2">
                <input value={drawerQa} onChange={e => setDrawerQa(e.target.value)}
                  onKeyDown={e => e.key === "Enter" && drawerQaAsk()}
                  placeholder="问研伴：结合这篇论文提问…"
                  className="h-9 flex-1 rounded-lg border border-gray-200 px-3 text-[13px] outline-none focus:border-primary-400" />
                <button onClick={drawerQaAsk}
                  className="h-9 rounded-lg bg-primary-600 px-3 text-[12.5px] text-white hover:bg-primary-700">问研伴</button>
              </div>
              <iframe title="pdf" src={pdfUrl} className="flex-1" />
            </div>
          ) : (
            <div className="flex flex-1 items-center justify-center text-[13px] text-gray-400">加载中…</div>
          )}
        </div>
      )}
    </div>
  );
}
