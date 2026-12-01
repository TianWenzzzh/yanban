import { useCallback, useEffect, useRef, useState } from "react";

type Face = "AIP" | "A2A";
interface FaceResult {
  trips: number;
  elapsed: number;
  text: string;
  endpoint: string;
  sessionId: string;
  taskId: string;
  rpcId?: string;
}

type FaceState = { kind: "idle" | "running" } | { kind: "ok"; result: FaceResult } | { kind: "error"; detail: string };
interface AmpRecord { ts: string; duration_ms: number | null; code: number }
type AmpState = { kind: "loading" | "error" } | { kind: "loaded"; records: AmpRecord[] };
interface TraceRecord {
  trace_id: string;
  occurred_at: string;
  ui_task_id: string | null;
  stage_key: string | null;
  system_key: string;
  event_type: string;
  status: string;
  evidence_kind: string;
  parent_trace_id: string | null;
}
interface TraceSummary {
  stage_key: string | null;
  outcome: string;
  incomplete: boolean;
  incomplete_reasons: string[];
  task_ids: Record<string, string[]>;
}
interface TraceData {
  capture_status: "CAPTURED" | "NOT_CAPTURED";
  record_count: number;
  records: TraceRecord[];
  summary: TraceSummary[];
  truncated: boolean;
}
type TraceState = { kind: "idle" | "loading" } | { kind: "error"; detail: string } | { kind: "loaded"; data: TraceData };

const DEMO_QUERY = "multi-agent collaboration";
const ID_FIELDS = [
  ["amp_session_id", "AMP session"],
  ["amp_task_id", "AMP task"],
  ["aip_session_id", "AIP session"],
  ["aip_task_id", "AIP task"],
  ["a2a_session_id", "A2A session"],
  ["a2a_task_id", "A2A task"],
  ["rpc_id", "A2A JSON-RPC"],
  ["wutong_task_id", "梧桐 partner task"],
] as const;
const EVIDENCE_LABELS: Record<string, string> = {
  real: "real · 非回环端点",
  loopback: "loopback · 回环/内网",
  example: "example · 示例",
  replay: "replay · 回放",
  unknown: "unknown · 未知",
};
const OUTCOME_LABELS: Record<string, string> = {
  succeeded: "成功", failed: "失败", pending: "进行中", unknown: "未知",
};

async function checkFace(face: Face, query: string, uiTaskId: string, stop: AbortSignal): Promise<FaceState> {
  const timeLimit = AbortSignal.timeout(20_000);
  try {
    const url = `/protocol/${face.toLowerCase()}?${new URLSearchParams({ query, ui_task_id: uiTaskId })}`;
    const response = await fetch(url, { signal: AbortSignal.any([stop, timeLimit]) });
    if (!response.ok) return { kind: "error", detail: `HTTP ${response.status}` };
    const result = await response.json();
    if (result?.face !== face || typeof result.result_text !== "string" ||
        !Number.isInteger(result.round_trips) || result.round_trips < 0 ||
        !Number.isFinite(result.elapsed_ms) || result.elapsed_ms < 0 ||
        typeof result.session_id !== "string" || !result.session_id ||
        typeof result.task_id !== "string" || !result.task_id ||
        (face === "A2A" && (typeof result.rpc_id !== "string" || !result.rpc_id))) {
      return { kind: "error", detail: "网关未返回可核对的结果与显式 ID。" };
    }
    if (result.error || !result.result_text.trim()) {
      return { kind: "error", detail: typeof result.error === "string" && result.error ? result.error : "网关未返回结果正文。" };
    }
    return { kind: "ok", result: {
      trips: result.round_trips, elapsed: result.elapsed_ms, text: result.result_text,
      endpoint: typeof result.endpoint === "string" ? result.endpoint : "未记录",
      sessionId: result.session_id, taskId: result.task_id,
      rpcId: face === "A2A" ? result.rpc_id : undefined,
    } };
  } catch {
    return { kind: "error", detail: timeLimit.aborted ? "等待网关超时。" : "暂时无法读取网关结果。" };
  }
}

export default function ProtocolDemo() {
  const [query, setQuery] = useState(DEMO_QUERY);
  const [aip, setAip] = useState<FaceState>({ kind: "idle" });
  const [a2a, setA2a] = useState<FaceState>({ kind: "idle" });
  const [amp, setAmp] = useState<AmpState>({ kind: "loading" });
  const [traceTaskId, setTraceTaskId] = useState("");
  const [traceStart, setTraceStart] = useState("");
  const [traceEnd, setTraceEnd] = useState("");
  const [trace, setTrace] = useState<TraceState>({ kind: "idle" });
  const activeRun = useRef<AbortController | null>(null);
  const activeAmp = useRef<AbortController | null>(null);
  const activeTrace = useRef<AbortController | null>(null);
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

  const loadTrace = useCallback(async (taskId: string, startAt = traceStart, endAt = traceEnd) => {
    activeTrace.current?.abort();
    const id = taskId.trim();
    if (!id) {
      setTrace({ kind: "error", detail: "请输入界面任务 ID。" });
      return;
    }
    const controller = new AbortController();
    activeTrace.current = controller;
    setTrace({ kind: "loading" });
    const params = new URLSearchParams({ ui_task_id: id });
    if (startAt.trim()) params.set("start_at", startAt.trim());
    if (endAt.trim()) params.set("end_at", endAt.trim());
    try {
      const response = await fetch(`/companion/interop/traces?${params}`, {
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8_000)]),
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      if (!["CAPTURED", "NOT_CAPTURED"].includes(data?.capture_status) ||
          !Number.isInteger(data.record_count) || !Array.isArray(data.records) || !Array.isArray(data.summary)) {
        throw new Error("取证格式不完整");
      }
      if (!controller.signal.aborted) setTrace({ kind: "loaded", data });
    } catch {
      if (!controller.signal.aborted) setTrace({ kind: "error", detail: "取证读取失败，请检查任务 ID 与 UTC 时间窗。" });
    }
  }, [traceEnd, traceStart]);

  useEffect(() => {
    void loadAmp();
    return () => {
      activeRun.current?.abort();
      activeAmp.current?.abort();
      activeTrace.current?.abort();
    };
  }, [loadAmp]);

  const runDemo = async () => {
    if (activeRun.current) return;
    const controller = new AbortController();
    activeRun.current = controller;
    const uiTaskId = `ui-protocol-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
    setTraceTaskId(uiTaskId);
    setAip({ kind: "running" });
    setA2a({ kind: "running" });
    const topic = query.trim() || DEMO_QUERY;
    const runFace = async (face: Face, show: (state: FaceState) => void) => {
      const state = await checkFace(face, topic, uiTaskId, controller.signal);
      if (!controller.signal.aborted) show(state);
    };
    await Promise.all([runFace("AIP", setAip), runFace("A2A", setA2a)]);
    activeRun.current = null;
    if (!controller.signal.aborted) {
      void loadAmp();
      void loadTrace(uiTaskId, "", "");
    }
  };

  return (
    <div className="h-screen min-w-0 flex-1 overflow-y-auto bg-slate-50 px-4 py-6 sm:p-8">
      <div className="mx-auto max-w-5xl">
        <header className="rounded-2xl border border-primary-100 bg-white p-5 sm:p-7">
          <p className="text-xs font-semibold text-primary-700">全球校园 · 智能体互联</p>
          <h1 className="mt-2 text-2xl font-bold text-slate-900">双协议面演示</h1>
          <p className="mt-2 text-sm leading-6 text-slate-700">用相同的检索词从 AIP 和 A2A 调用网关，比较样例工具的返回内容、耗时、往返次数与显式任务 ID。</p>
          <p className="mt-2 text-xs text-slate-600">未捕获的协议关联保持未知；梧桐平台记录需另行核对</p>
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

        <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-4 sm:p-5" aria-labelledby="trace-heading">
          <h2 id="trace-heading" className="font-semibold text-slate-900">跨协议取证</h2>
          <p className="mt-1 text-xs leading-5 text-slate-600">只读取显式 ID 与证据标签，不保存请求/响应正文。real 仅表示非回环端点，不自动证明跨平台配对。</p>
          <form className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-[1.4fr_1fr_1fr_auto]" onSubmit={event => {
            event.preventDefault();
            void loadTrace(traceTaskId);
          }}>
            <label className="min-w-0 text-xs text-slate-700">
              界面任务 ID
              <input value={traceTaskId} onChange={event => setTraceTaskId(event.target.value)} maxLength={160}
                className="mt-1 block h-10 w-full rounded-lg border border-slate-300 px-2" />
            </label>
            <label className="min-w-0 text-xs text-slate-700">
              UTC 起始（可选）
              <input value={traceStart} onChange={event => setTraceStart(event.target.value)} maxLength={40}
                placeholder="2026-11-28T00:00:00Z" className="mt-1 block h-10 w-full rounded-lg border border-slate-300 px-2" />
            </label>
            <label className="min-w-0 text-xs text-slate-700">
              UTC 结束（可选）
              <input value={traceEnd} onChange={event => setTraceEnd(event.target.value)} maxLength={40}
                placeholder="2026-11-29T00:00:00Z" className="mt-1 block h-10 w-full rounded-lg border border-slate-300 px-2" />
            </label>
            <button type="submit" disabled={trace.kind === "loading"} className="btn-secondary !h-10 self-end">查询取证</button>
          </form>
          <div aria-live="polite" className="mt-4">
            {trace.kind === "idle" && <p className="text-sm text-slate-600">运行演示后自动查询，或输入历史界面任务 ID。</p>}
            {trace.kind === "loading" && <p className="text-sm text-slate-700">正在读取取证记录…</p>}
            {trace.kind === "error" && <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-900">{trace.detail}</p>}
            {trace.kind === "loaded" && trace.data.capture_status === "NOT_CAPTURED" && (
              <div className="rounded-xl bg-slate-50 p-3 text-sm text-slate-700">
                <p className="font-semibold">NOT_CAPTURED · 未捕获</p>
                <p className="mt-1">当前任务与 UTC 时间窗内没有可核对记录，不推测协议关联。</p>
              </div>
            )}
            {trace.kind === "loaded" && trace.data.capture_status === "CAPTURED" && (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  <p className="font-semibold text-slate-900">CAPTURED · 已捕获 {trace.data.record_count} 条记录</p>
                  {trace.data.truncated && <span className="rounded-full bg-amber-50 px-2 py-1 text-xs text-amber-900">记录较多，当前仅展示前 1000 条</span>}
                </div>
                {trace.data.summary.map((item, index) => (
                  <article key={`${item.stage_key || "unknown"}-${index}`} className="rounded-xl border border-slate-200 p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="text-sm font-semibold text-slate-900">{item.stage_key || "未知阶段"}</h3>
                      <span className={`rounded-full px-2 py-1 text-xs ${item.incomplete ? "bg-amber-50 text-amber-900" : "bg-slate-100 text-slate-700"}`}>
                        {OUTCOME_LABELS[item.outcome] || item.outcome}{item.incomplete ? " · 链路不完整" : " · 链路完整"}
                      </span>
                    </div>
                    {item.incomplete_reasons.length > 0 && <p className="mt-2 text-xs text-amber-800">缺项：{item.incomplete_reasons.join("、")}</p>}
                    <dl className="mt-3 grid gap-x-4 gap-y-2 sm:grid-cols-2">
                      {ID_FIELDS.map(([field, label]) => {
                        const ids = item.task_ids?.[field] || [];
                        return <div key={field} className="min-w-0">
                          <dt className="text-xs text-slate-500">{label}</dt>
                          <dd className={`break-all font-mono text-xs ${ids.length ? "text-slate-800" : "text-slate-400"}`}>{ids.length ? ids.join("、") : "未捕获"}</dd>
                        </div>;
                      })}
                    </dl>
                  </article>
                ))}
                <div className="max-h-80 overflow-auto rounded-xl border border-slate-200">
                  <table className="w-full text-left text-xs leading-6">
                    <thead className="sticky top-0 bg-slate-50"><tr><th scope="col">UTC 时间</th><th scope="col">阶段</th><th scope="col">事件</th><th scope="col">状态</th><th scope="col">证据标签</th></tr></thead>
                    <tbody>{trace.data.records.map(record => (
                      <tr key={record.trace_id} className="border-t border-slate-100">
                        <td className="whitespace-nowrap px-2 py-2">{record.occurred_at}</td>
                        <td className="px-2 py-2">{record.stage_key || "未知"}</td>
                        <td className="px-2 py-2">{record.event_type}</td>
                        <td className="px-2 py-2">{record.status}</td>
                        <td className="px-2 py-2">{EVIDENCE_LABELS[record.evidence_kind] || record.evidence_kind}</td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        </section>

        <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-4 sm:p-5" aria-labelledby="amp-heading">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="amp-heading" className="font-semibold text-slate-900">Leader 的 AMP 最新记录</h2>
            <button type="button" onClick={() => void loadAmp()} disabled={amp.kind === "loading"} className="btn-secondary">刷新记录</button>
          </div>
          <p className="mt-1 text-xs text-slate-500">该列表不自动与上方界面任务关联；需显式 AMP ID 才能进入取证链。</p>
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
                      <td>{record?.code ?? "未记录"}</td>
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
          <p className="mt-1 break-all text-xs text-slate-600">端点：{state.result.endpoint}</p>
          <dl className="mt-2 space-y-1 font-mono text-xs">
            <div><dt className="inline text-slate-500">session：</dt><dd className="inline break-all">{state.result.sessionId}</dd></div>
            <div><dt className="inline text-slate-500">task：</dt><dd className="inline break-all">{state.result.taskId}</dd></div>
            {state.result.rpcId && <div><dt className="inline text-slate-500">JSON-RPC：</dt><dd className="inline break-all">{state.result.rpcId}</dd></div>}
          </dl>
          <p className="mt-2 text-xs text-slate-600">网关协议响应 · 模拟文献数据</p>
          <pre className="mt-3 max-h-64 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-slate-50 p-3 text-xs leading-6">{state.result.text}</pre>
        </>}
      </div>
    </section>
  );
}
