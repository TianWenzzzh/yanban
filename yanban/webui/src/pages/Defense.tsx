import { useCallback, useEffect, useRef, useState } from "react";
import type { PageKey } from "../components/Sidebar";
import { sampleLicense, samplePapers, sampleQuestion, sampleTitle } from "../lib/finalsSample";

type HashRecord = {
  status: "captured" | "unknown";
  sha256: string | null;
  reason?: string;
  bytes?: number | null;
};
type Manifest = {
  schema_version: number;
  captured_at: string;
  entry: HashRecord & { path: string };
  bundle: HashRecord & { asset_count: number; total_bytes: number; algorithm: string };
  assets: { path: string; sha256: string; bytes: number }[];
  deployment: HashRecord;
  library_package: HashRecord & { project_id: string | null; exported_at: string | null };
};

const PRESENTATION_MS = 5 * 60 * 1000;
const SWITCH_MS = 15 * 1000;

function clock(milliseconds: number): string {
  const seconds = Math.max(0, Math.ceil(milliseconds / 1000));
  return `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
}

function Fingerprint({ label, record, testId }: { label: string; record: HashRecord; testId: string }) {
  return (
    <div className="min-w-0 rounded-xl border border-slate-200 p-3 dark:border-slate-700">
      <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</p>
      <code data-testid={testId} className="mt-1 block break-all text-xs text-slate-800 dark:text-slate-200">
        {record.sha256 || "未知"}
      </code>
      {record.status === "unknown" && record.reason && (
        <p className="mt-1 text-xs leading-5 text-amber-700 dark:text-amber-300">{record.reason}</p>
      )}
    </div>
  );
}

export default function Defense({ onNavigate }: { onNavigate: (page: PageKey) => void }) {
  const initialProject = useRef(new URLSearchParams(window.location.search).get("project") || "");
  const [mode, setMode] = useState<"online" | "offline">("online");
  const [health, setHealth] = useState<"checking" | "ready" | "degraded">("checking");
  const [autoDegraded, setAutoDegraded] = useState(false);
  const [switchLeft, setSwitchLeft] = useState<number | null>(null);
  const switchDeadline = useRef<number | null>(null);
  const [remaining, setRemaining] = useState(PRESENTATION_MS);
  const [timerRunning, setTimerRunning] = useState(false);
  const timerDeadline = useRef<number | null>(null);
  const [projectInput, setProjectInput] = useState(initialProject.current);
  const [activeProject, setActiveProject] = useState(initialProject.current);
  const [manifest, setManifest] = useState<Manifest | null>(null);
  const [manifestState, setManifestState] = useState<"loading" | "ready" | "error">("loading");
  const [manifestError, setManifestError] = useState("");
  const healthRequest = useRef(0);
  const healthAbort = useRef<AbortController | null>(null);
  const manifestRequest = useRef(0);
  const manifestAbort = useRef<AbortController | null>(null);
  const switching = switchLeft !== null;

  const cancelSwitch = useCallback(() => {
    switchDeadline.current = null;
    setSwitchLeft(null);
  }, []);

  const showOffline = useCallback(() => {
    healthAbort.current?.abort();
    healthRequest.current += 1;
    cancelSwitch();
    setMode("offline");
  }, [cancelSwitch]);

  const degrade = useCallback(() => {
    showOffline();
    setAutoDegraded(true);
    setHealth("degraded");
  }, [showOffline]);

  const checkHealth = useCallback(async (activate: boolean) => {
    if (!navigator.onLine) {
      degrade();
      return;
    }
    healthAbort.current?.abort();
    const controller = new AbortController();
    healthAbort.current = controller;
    const request = ++healthRequest.current;
    setHealth("checking");
    try {
      const response = await fetch("/health", { cache: "no-store", signal: controller.signal });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const payload = await response.json();
      if (payload?.status !== "ok") throw new Error("健康检查未返回 ok");
      if (request !== healthRequest.current) return;
      setHealth("ready");
      setAutoDegraded(false);
      if (activate) setMode("online");
    } catch (error) {
      if (controller.signal.aborted || request !== healthRequest.current) return;
      if (!navigator.onLine) {
        degrade();
        return;
      }
      cancelSwitch();
      setAutoDegraded(true);
      setHealth("degraded");
      setMode("offline");
      setManifestError("");
      console.warn("答辩在线检查失败", error);
    }
  }, [cancelSwitch, degrade]);

  useEffect(() => {
    void checkHealth(true);
    const offline = () => degrade();
    const online = () => {
      setHealth("checking");
    };
    window.addEventListener("offline", offline);
    window.addEventListener("online", online);
    return () => {
      window.removeEventListener("offline", offline);
      window.removeEventListener("online", online);
      healthAbort.current?.abort();
      manifestAbort.current?.abort();
    };
  }, [checkHealth, degrade]);
  useEffect(() => {
    if (!switching) return;
    const tick = () => {
      const left = Math.max(0, (switchDeadline.current ?? 0) - performance.now());
      setSwitchLeft(left);
      if (left === 0) {
        switchDeadline.current = null;
        setSwitchLeft(null);
        showOffline();
      }
    };
    tick();
    const interval = window.setInterval(tick, 250);
    return () => window.clearInterval(interval);
  }, [switching, showOffline]);

  useEffect(() => {
    if (!timerRunning) return;
    const tick = () => {
      const left = Math.max(0, (timerDeadline.current ?? 0) - performance.now());
      setRemaining(left);
      if (left === 0) {
        timerDeadline.current = null;
        setTimerRunning(false);
      }
    };
    tick();
    const interval = window.setInterval(tick, 250);
    return () => window.clearInterval(interval);
  }, [timerRunning]);

  const loadManifest = useCallback(async (projectId: string) => {
    manifestAbort.current?.abort();
    const controller = new AbortController();
    manifestAbort.current = controller;
    const request = ++manifestRequest.current;
    setManifestState("loading");
    setManifestError("");
    setManifest(null);
    try {
      const query = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
      const response = await fetch(`/companion/defense/manifest${query}`, {
        cache: "no-store", signal: controller.signal,
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const payload = await response.json();
      if (request !== manifestRequest.current) return;
      if (payload?.schema_version !== 1 || !payload.entry || !payload.bundle || !payload.deployment) {
        throw new Error("材料指纹格式不完整");
      }
      setManifest(payload as Manifest);
      setActiveProject(projectId);
      setManifestState("ready");
    } catch (error) {
      if (controller.signal.aborted || request !== manifestRequest.current) return;
      setManifestState("error");
      setManifestError(error instanceof Error ? error.message : "材料指纹读取失败");
    }
  }, []);

  useEffect(() => { void loadManifest(initialProject.current); }, [loadManifest]);

  const startSwitch = () => {
    if (health !== "ready" || !navigator.onLine) return;
    setMode("online");
    switchDeadline.current = performance.now() + SWITCH_MS;
    setSwitchLeft(SWITCH_MS);
  };

  const startTimer = () => {
    if (remaining === 0) setRemaining(PRESENTATION_MS);
    timerDeadline.current = performance.now() + (remaining || PRESENTATION_MS);
    setTimerRunning(true);
  };

  const pauseTimer = () => {
    setRemaining(Math.max(0, (timerDeadline.current ?? 0) - performance.now()));
    timerDeadline.current = null;
    setTimerRunning(false);
  };

  const statusText = health === "checking" ? "在线检查中…"
    : health === "degraded" ? "热点不可用 · 已切换离线示例"
      : mode === "offline" ? "离线示例 · 不依赖服务" : "在线 · 工作台可用";

  return (
    <div className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">
      <div className="mx-auto max-w-6xl">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="label-caps text-primary-700 dark:text-primary-300">AIC FINALS · PRESENTATION</p>
            <h1 className="mt-2 text-2xl font-bold text-slate-900 dark:text-white sm:text-3xl">答辩模式</h1>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600 dark:text-slate-300">
              在线展示真实工作台；热点不稳定时显式切换离线示例，绝不把示例说成实时结果。
            </p>
          </div>
          <div role="status" className={`rounded-full px-3 py-1.5 text-sm font-medium ${
            health === "degraded" ? "bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200"
              : mode === "offline" ? "bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-200"
                : "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200"
          }`}>{statusText}</div>
        </header>

        <section className="mt-6 rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800 sm:p-5" aria-label="演示控制">
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" className="btn-primary" onClick={startSwitch} disabled={switching}>开始 15 秒切换演练</button>
            {switching && <button type="button" className="btn-secondary" onClick={cancelSwitch}>取消切换演练</button>}
            <button type="button" className="btn-secondary" aria-pressed={mode === "offline"} onClick={showOffline}>离线示例</button>
            <button type="button" className="btn-secondary" aria-pressed={mode === "online"} onClick={() => { cancelSwitch(); void checkHealth(true); }}>在线工作台</button>
            {(health === "degraded" || autoDegraded) && <button type="button" className="btn-secondary" onClick={() => void checkHealth(true)}>重新检测在线状态</button>}
          </div>
          {switching && (
            <p className="mt-3 text-sm font-medium text-amber-700 dark:text-amber-300">
              <span data-testid="switch-countdown">{Math.ceil((switchLeft ?? 0) / 1000)} 秒</span>后自动切换离线示例；可随时取消。
            </p>
          )}
        </section>

        <div className="mt-5 grid gap-5 xl:grid-cols-[minmax(0,1fr)_280px]">
          <section className="min-w-0 rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800 sm:p-6" aria-label="答辩展示">
            {mode === "online" ? (
              <>
                <p className="text-xs font-semibold text-emerald-700 dark:text-emerald-300">在线 · 真实工作流</p>
                <h2 className="mt-2 text-xl font-bold text-slate-900 dark:text-white">从问题到可核验证据</h2>
                <p className="mt-3 text-sm leading-6 text-slate-600 dark:text-slate-300">
                  按“提出研究问题 → 文献检索与精读 → 多智能体协作 → 协议取证 → 报告导出”的顺序演示。
                  现场以实际返回内容为准；未知指标和未捕获关联保持未知。
                </p>
                <div className="mt-5 grid gap-3 sm:grid-cols-3">
                  {([
                    ["companion", "科研对话", "提交问题并展示过程"],
                    ["library", "文献库", "精读、批注与开放包"],
                    ["protocol", "协议演示", "查看显式 ID 与证据标签"],
                  ] as const).map(([page, title, detail]) => (
                    <button key={page} type="button" className="min-w-0 rounded-xl border border-slate-200 p-4 text-left hover:border-primary-300 dark:border-slate-700"
                      onClick={() => onNavigate(page)}>
                      <span className="font-semibold text-slate-900 dark:text-white">{title}</span>
                      <span className="mt-1 block text-xs leading-5 text-slate-500 dark:text-slate-400">{detail}</span>
                    </button>
                  ))}
                </div>
                <button type="button" className="btn-primary mt-5" onClick={() => onNavigate("companion")}>进入科研工作台</button>
              </>
            ) : (
              <>
                <p className="text-xs font-semibold text-amber-700 dark:text-amber-300">离线示例 · 不是实时结果</p>
                <h2 className="mt-2 text-xl font-bold text-slate-900 dark:text-white sm:text-2xl">{sampleTitle}</h2>
                <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">{sampleQuestion}</p>
                <div className="mt-4 grid gap-3 lg:grid-cols-2">
                  {samplePapers.map(paper => (
                    <article key={paper.id} className="min-w-0 rounded-xl border border-slate-200 p-4 dark:border-slate-700">
                      <h3 className="font-semibold text-slate-900 dark:text-white">{paper.name}</h3>
                      <p className="mt-1 break-words text-xs leading-5 text-slate-600 dark:text-slate-300">{paper.title}</p>
                      <p className="mt-3 text-sm text-slate-700 dark:text-slate-200">{paper.finding}</p>
                      <details className="mt-3 rounded-lg bg-slate-50 p-3 dark:bg-slate-900/50">
                        <summary className="cursor-pointer text-sm font-medium text-primary-700 dark:text-primary-300">展开摘要证据</summary>
                        <blockquote lang="en" className="mt-2 border-l-2 border-primary-200 pl-3 text-xs leading-5 text-slate-700 dark:text-slate-300">{paper.quote}</blockquote>
                      </details>
                      <a href={paper.url} target="_blank" rel="noreferrer" className="mt-3 inline-block break-all text-xs text-primary-700 underline dark:text-primary-300">arXiv:{paper.id}</a>
                    </article>
                  ))}
                </div>
                <div className="mt-4 rounded-xl bg-amber-50 p-4 dark:bg-amber-900/20">
                  <h3 className="font-semibold text-slate-900 dark:text-white">同条件效果对比</h3>
                  <p className="mt-1 text-sm text-slate-700 dark:text-slate-200"><strong>未知</strong>。摘要未提供同一测试条件下的可比指标。</p>
                  <a href={sampleLicense} target="_blank" rel="noreferrer" className="mt-2 inline-block text-xs text-primary-700 underline dark:text-primary-300">摘要节选许可：CC BY 4.0</a>
                </div>
              </>
            )}
          </section>

          <aside className="min-w-0 space-y-5">
            <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800" aria-label="演示计时器">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">演示计时器</h2>
              <p data-testid="presentation-timer" aria-label="演示剩余时间" className="mt-2 font-mono text-4xl font-bold tabular-nums text-slate-900 dark:text-white">{clock(remaining)}</p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">5 分钟倒计时 · 使用单调时钟，系统时间变化不会造成漂移</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {timerRunning
                  ? <button type="button" className="btn-secondary" onClick={pauseTimer}>暂停计时</button>
                  : <button type="button" className="btn-primary" onClick={startTimer}>{remaining < PRESENTATION_MS && remaining > 0 ? "继续计时" : "开始计时"}</button>}
                <button type="button" className="btn-secondary" onClick={() => { timerDeadline.current = null; setTimerRunning(false); setRemaining(PRESENTATION_MS); }}>重置计时</button>
              </div>
            </section>

            <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800" aria-label="现场提示">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">现场提示</h2>
              <ul className="mt-2 list-disc space-y-2 pl-5 text-xs leading-5 text-slate-600 dark:text-slate-300">
                <li>热点失败时先切离线，不反复刷新在线请求。</li>
                <li>恢复网络后点“重新检测在线状态”，再切回在线。</li>
                <li>real 只表示非回环端点，不自动证明跨平台配对。</li>
              </ul>
            </section>
          </aside>
        </div>

        <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800 sm:p-5" aria-label="材料指纹">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold text-slate-900 dark:text-white">材料指纹</h2>
              <p className="mt-1 text-xs leading-5 text-slate-500 dark:text-slate-400">入口 HTML、静态资源、开放文献包与部署 SHA；缺失时显示未知。</p>
            </div>
            <div className="flex w-full flex-wrap gap-2 sm:w-auto">
              <label className="sr-only" htmlFor="fingerprint-project">指纹项目 ID</label>
              <input id="fingerprint-project" value={projectInput} onChange={event => setProjectInput(event.target.value)}
                placeholder="可选：项目 ID" className="min-w-0 flex-1 border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-600 dark:bg-slate-900 sm:w-48" />
              <button type="button" className="btn-secondary" onClick={() => void loadManifest(projectInput.trim())}>加载指纹</button>
              <button type="button" className="btn-secondary" onClick={() => void loadManifest(activeProject)}>刷新指纹</button>
            </div>
          </div>
          {manifestState === "loading" && <p role="status" className="mt-4 text-sm text-slate-500">正在读取真实材料指纹…</p>}
          {manifestState === "error" && <p role="alert" className="mt-4 text-sm text-red-700 dark:text-red-300">材料指纹读取失败：{manifestError}</p>}
          {manifest && (
            <>
              <p className="mt-4 break-words text-xs text-slate-500 dark:text-slate-400">采样时间（UTC）：{manifest.captured_at}</p>
              <div className="mt-3 grid gap-3 md:grid-cols-2">
                <Fingerprint label="入口 HTML · /" record={manifest.entry} testId="defense-entry-sha" />
                <Fingerprint label={`静态资源集合 · ${manifest.bundle.asset_count} 项`} record={manifest.bundle} testId="defense-bundle-sha" />
                <Fingerprint label="部署 SHA · AIC_DEPLOYMENT_SHA" record={manifest.deployment} testId="defense-deployment-sha" />
                <Fingerprint label={`开放文献包 · ${manifest.library_package.project_id || "未选择项目"}`} record={manifest.library_package} testId="defense-package-sha" />
              </div>
              {manifest.assets.length > 0 && (
                <details className="mt-4 rounded-xl bg-slate-50 p-3 dark:bg-slate-900/50">
                  <summary className="cursor-pointer text-sm font-medium text-primary-700 dark:text-primary-300">查看 {manifest.assets.length} 个静态资源 SHA</summary>
                  <ul className="mt-3 space-y-2">
                    {manifest.assets.map(asset => (
                      <li key={asset.path} className="min-w-0 text-xs text-slate-600 dark:text-slate-300">
                        <span className="break-all font-medium text-slate-800 dark:text-slate-200">{asset.path}</span>
                        <code className="mt-0.5 block break-all">{asset.sha256}</code>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
              <p className="mt-4 text-xs leading-5 text-slate-500 dark:text-slate-400">指纹只证明采样时的文件字节，不证明服务可用、指标权威或跨平台真实配对。</p>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
