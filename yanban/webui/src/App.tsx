import { lazy, Suspense, useEffect, useState } from "react";
import Sidebar, { type PageKey } from "./components/Sidebar";
const Companion = lazy(() => import("./pages/Companion"));
const FinalsSample = lazy(() => import("./pages/FinalsSample"));
const Workbench = lazy(() => import("./pages/Workbench"));
const TaskHistory = lazy(() => import("./pages/TaskHistory"));
const DataOverview = lazy(() => import("./pages/DataOverview"));
const ProtocolDemo = lazy(() => import("./pages/ProtocolDemo"));
const Reader = lazy(() => import("./pages/Reader"));
const Library = lazy(() => import("./pages/Library"));
const Settings = lazy(() => import("./pages/Settings"));
const Defense = lazy(() => import("./pages/Defense"));

const PAGES: PageKey[] = ["companion", "workbench", "history", "data", "protocol", "settings", "sample", "reader", "library", "defense"];
export type ThemeMode = "light" | "dark" | "system";

/** 主题与落地页提到 App 层：暗色要覆盖全部页面，深链要能直达任意一页。 */
function readQuery(key: string): string {
  return new URLSearchParams(window.location.search).get(key) || "";
}

function readTheme(): ThemeMode {
  const fromUrl = readQuery("dark");
  if (fromUrl === "1" || fromUrl === "0") return fromUrl === "1" ? "dark" : "light";
  const stored = localStorage.getItem("yanban-theme");
  if (stored === "light" || stored === "dark" || stored === "system") return stored;
  const legacy = localStorage.getItem("yanban-dark");
  if (legacy === "1" || legacy === "0") return legacy === "1" ? "dark" : "light";
  return "system";
}

export default function App() {
  const defaultPage = (import.meta.env.VITE_DEFAULT_UI as PageKey) || "workbench";
  const [page, setPage] = useState<PageKey>(() => {
    const fromUrl = readQuery("page");
    return PAGES.includes(fromUrl as PageKey) ? (fromUrl as PageKey) : defaultPage;
  });
  const [theme, setTheme] = useState<ThemeMode>(readTheme);
  const [systemDark, setSystemDark] = useState(() => window.matchMedia("(prefers-color-scheme: dark)").matches);
  const dark = theme === "dark" || (theme === "system" && systemDark);
  const [reopenTaskId, setReopenTaskId] = useState<string | null>(() => page === "workbench" ? readQuery("task") || null : null);
  const [researchTopic, setResearchTopic] = useState("");

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const update = () => setSystemDark(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", dark ? "#0f172a" : "#ffffff");
    localStorage.setItem("yanban-theme", theme);
  }, [dark, theme]);

  const cycleTheme = () => setTheme(current => current === "dark" ? "light" : current === "light" ? "system" : "dark");

  // 侧栏换页时 URL 原本一动不动：屏幕上已经是「数据概览」，地址栏还写着 ?page=companion
  // ⇒ 刷新、分享、发深链都会跳回进入时那一页。主题既然承诺了"可用 ?dark=1 深链"，页面也该同样可分享。
  useEffect(() => {
    const u = new URL(window.location.href);
    u.searchParams.set("page", page);
    if (page === "workbench" && reopenTaskId) u.searchParams.set("task", reopenTaskId);
    else u.searchParams.delete("task");
    window.history.replaceState({}, "", u);
  }, [page, reopenTaskId]);

  const openTask = (taskId: string) => {
    setResearchTopic("");
    setReopenTaskId(taskId);
    setPage("workbench");
  };

  const navigate = (p: PageKey) => {
    if (p !== page) {
      setReopenTaskId(null);
      setResearchTopic("");
    }
    setPage(p);
  };

  const startCollaboration = (topic: string) => {
    setResearchTopic(topic);
    setReopenTaskId(null);
    setPage("workbench");
  };

  return (
    <div className="flex min-h-screen bg-gray-50 text-gray-900">
      <Sidebar page={page} onNavigate={navigate} theme={theme} dark={dark} onCycleTheme={cycleTheme} />
      <main className="flex min-w-0 flex-1 flex-col">
        <Suspense fallback={<div className="flex flex-1 items-center justify-center p-8 text-sm text-gray-500">加载页面…</div>}>
          {page === "companion" && <Companion onOpenSample={() => navigate("sample")} onOpenProtocol={() => navigate("protocol")} onCollaborate={startCollaboration} />}
          {page === "sample" && <FinalsSample onBack={() => navigate("companion")} />}
          {page === "workbench" && <Workbench taskId={reopenTaskId} onTaskChange={setReopenTaskId} initialTopic={researchTopic} />}
          {page === "history" && <TaskHistory onOpen={openTask} />}
          {page === "data" && <DataOverview />}
          {page === "protocol" && <ProtocolDemo />}
          {page === "reader" && <Reader />}
          {page === "library" && <Library />}
          {page === "settings" && <Settings />}
          {page === "defense" && <Defense onNavigate={navigate} />}
        </Suspense>
      </main>
    </div>
  );
}
