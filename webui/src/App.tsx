import { useState } from "react";
import Sidebar, { type PageKey } from "./components/Sidebar";
import Workbench from "./pages/Workbench";
import TaskHistory from "./pages/TaskHistory";
import DataOverview from "./pages/DataOverview";
import ProtocolDemo from "./pages/ProtocolDemo";
import Settings from "./pages/Settings";

export default function App() {
  const [page, setPage] = useState<PageKey>("workbench");
  const [reopenTaskId, setReopenTaskId] = useState<string | null>(null);

  const openTask = (taskId: string) => {
    setReopenTaskId(taskId);
    setPage("workbench");
  };

  const navigate = (p: PageKey) => {
    if (p !== "workbench") setReopenTaskId(null);
    setPage(p);
  };

  return (
    <div className="flex min-h-screen bg-gray-50 text-gray-900">
      <Sidebar page={page} onNavigate={navigate} />
      <main className="flex min-w-0 flex-1 flex-col">
        {page === "workbench" && <Workbench reopenTaskId={reopenTaskId} />}
        {page === "history" && <TaskHistory onOpen={openTask} />}
        {page === "data" && <DataOverview />}
        {page === "protocol" && <ProtocolDemo />}
        {page === "settings" && <Settings />}
      </main>
    </div>
  );
}
