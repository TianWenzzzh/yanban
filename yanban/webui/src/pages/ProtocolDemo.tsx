import { useCallback, useEffect, useRef, useState } from "react";

type Face = "AIP" | "A2A";
interface FaceResult {
  trips: number;
  elapsed: number;
  text: string;
}

type FaceState = { kind: "idle" | "running" } | { kind: "ok"; result: FaceResult } | { kind: "error"; detail: string };
interface AmpRecord { ts: string; duration_ms: number | null; code: number }
type AmpState = { kind: "loading" | "error" } | { kind: "loaded"; records: AmpRecord[] };
const DEMO_QUERY = "multi-agent collaboration";

async function checkFace(face: Face, query: string, stop: AbortSignal): Promise<FaceState> {
  const timeLimit = AbortSignal.timeout(20_000);
  try {
    const url = `/protocol/${face.toLowerCase()}?${new URLSearchParams({ query })}`;
    const response = await fetch(url, { signal: AbortSignal.any([stop, timeLimit]) });
    if (!response.ok) return { kind: "error", detail: `HTTP ${response.status}` };
    const result = await response.json();
    if (result?.face !== face || result.error || typeof result.result_text !== "string" || !result.result_text.trim()) {
      return { kind: "error", detail: "网关未返回可核对的结果。" };
    }
    if (!Number.isInteger(result.round_trips) || result.round_trips < 0 ||
        !Number.isFinite(result.elapsed_ms) || result.elapsed_ms < 0) {
      return { kind: "error", detail: "网关返回的执行信息不完整。" };
    }
    return { kind: "ok", result: { trips: result.round_trips, elapsed: result.elapsed_ms, text: result.result_text } };
  } catch {
    return { kind: "error", detail: timeLimit.aborted ? "等待网关超时。" : "暂时无法读取网关结果。" };
  }
}

export default function ProtocolDemo() {
  const [query, setQuery] = useState(DEMO_QUERY);
  const [aip, setAip] = useState<FaceState>({ kind: "idle" });
  const [a2a, setA2a] = useState<FaceState>({ kind: "idle" });
  const [amp, setAmp] = useState<AmpState>({ kind: "loading" });
  const activeRun = useRef<AbortController | null>(null);
  const activeAmp = useRef<AbortController | null>(null);
  const running = aip.kind === "running" || a2a.kind === "running";

  const loadAmp = useCallback(async () => {
    activeAmp.current?.abort();
    const controller = new AbortController();
    activeAmp.current = controller;
    setAmp({ kind: "loading" });
    try {
      const response = await fetch("/amp/latest", { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8_000)]) });
      if (!response.ok) throw new Error("AMP 读取失败");
      const data = await response.json();
      if (!Array.isArray(data?.records)) throw new Error("AMP 格式不完整");
      if (!controller.signal.aborted) setAmp({ kind: "loaded", records: data.records });
    } catch {
      if (!controller.signal.aborted) setAmp({ kind: "error" });
    }
  }, []);

  useEffect(() => {
    void loadAmp();
    return () => { activeRun.current?.abort(); activeAmp.current?.abort(); };
  }, [loadAmp]);

  const runDemo = async () => {
    if (activeRun.current) return;
    const controller = new AbortController();
    activeRun.current = controller;
    setAip({ kind: "running" });
    setA2a({ kind: "running" });
    const topic = query.trim() || DEMO_QUERY;
    const runFace = async (face: Face, show: (state: FaceState) => void) => {
      const state = await checkFace(face, topic, controller.signal);
      if (!controller.signal.aborted) show(state);
    };
    await Promise.all([runFace("AIP", setAip), runFace("A2A", setA2a)]);
    activeRun.current = null;
    if (!controller.signal.aborted) void loadAmp();
  };

  return (
    <div className="h-screen min-w-0 flex-1 overflow-y-auto bg-slate-50 px-4 py-6 sm:p-8">
      <div className="mx-auto max-w-5xl">
        <header className="rounded-2xl border border-primary-100 bg-white p-5 sm:p-7">
          <p className="text-xs font-semibold text-primary-700">全球校园 · 智能体互联</p>
          <h1 className="mt-2 text-2xl font-bold text-slate-900">双协议面演示</h1>
          <p className="mt-2 text-sm leading-6 text-slate-700">用相同的检索词从 AIP 和 A2A 调用网关，比较样例工具的返回内容、耗时与往返次数。</p>
          <p className="mt-2 text-xs text-slate-600">梧桐平台记录需另行核对</p>
          <form className="mt-4 flex flex-wrap items-end gap-2" onSubmit={event => { event.preventDefault(); void runDemo(); }}>
            <label className="min-w-0 flex-1 basis-48 text-sm text-slate-700">
              演示检索词
              <input value={query} onChange={event => setQuery(event.target.value)} maxLength={160} disabled={running}
                className="mt-1 block h-11 w-full rounded-xl border border-slate-300 px-3" />
            </label>
            <button type="submit" disabled={running} className="btn-primary !h-11">{running ? "演示执行中…" : "运行双协议演示"}</button>
          </form>
        </header>

        <div className="mt-4 grid gap-3 md:grid-cols-2">
          <FaceCard face="AIP" description="国标 Direct RPC" state={aip} />
          <FaceCard face="A2A" description="AgentCard 与任务调用" state={a2a} />
        </div>

        <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-4 sm:p-5" aria-labelledby="amp-heading">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="amp-heading" className="font-semibold text-slate-900">Leader 的 AMP 记录</h2>
            <button type="button" onClick={() => void loadAmp()} disabled={amp.kind === "loading"} className="btn-secondary">刷新记录</button>
          </div>
          <div aria-live="polite" className="mt-3 text-sm text-slate-700">
            {amp.kind === "loading" && <p>正在读取 AMP 数据…</p>}
            {amp.kind === "error" && <p className="text-amber-800">暂无可核对的 AMP 数据，读取失败。</p>}
            {amp.kind === "loaded" && (amp.records.length === 0 ? <p>已读取，当前没有 AMP 记录。</p> : (
              <div className="max-h-64 overflow-auto">
                <table className="w-full text-left text-xs leading-6">
                  <thead><tr><th scope="col">时间</th><th scope="col">耗时</th><th scope="col">结果码</th></tr></thead>
                  <tbody>{amp.records.map((record, index) => (
                    <tr key={index} className="border-t border-slate-100">
                      <td>{record?.ts || "未记录"}</td>
                      <td>{typeof record?.duration_ms === "number" ? `${record.duration_ms} ms` : "未记录"}</td>
                      <td>{record?.code || "未记录"}</td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

function FaceCard({ face, description, state }: { face: Face; description: string; state: FaceState }) {
  return (
    <section className="min-w-0 rounded-2xl border border-slate-200 bg-white p-4 sm:p-5" aria-label={`${face} 协议面`}>
      <h2 className="font-semibold text-slate-900">{face} 协议面</h2>
      <p className="mt-1 text-xs text-slate-600">{description}</p>
      <div aria-live="polite" className="mt-3 text-sm text-slate-700">
        {state.kind === "idle" && <p>等待演示</p>}
        {state.kind === "running" && <p>正在调用…</p>}
        {state.kind === "error" && <div className="rounded-xl bg-amber-50 p-3 text-amber-900"><p className="font-semibold">{face} 调用未完成</p><p>{state.detail}</p></div>}
        {state.kind === "ok" && <>
          <p>往返 {state.result.trips} 次 · 耗时 {state.result.elapsed} ms</p>
          <p className="mt-1 text-xs text-slate-600">网关协议响应 · 模拟文献数据</p>
          <pre className="mt-3 max-h-64 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-slate-50 p-3 text-xs leading-6">{state.result.text}</pre>
        </>}
      </div>
    </section>
  );
}
