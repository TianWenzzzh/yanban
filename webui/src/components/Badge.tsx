import { STATE_LABELS, stateKind } from "../constants";

// 状态徽章：配色语义对齐旧 ui.html——completed 绿 / running 橙 / failed 红 / awaiting 紫
const KIND_CLASS: Record<string, string> = {
  done: "bg-green-100 text-green-700",
  running: "bg-orange-100 text-orange-700",
  failed: "bg-red-100 text-red-700",
  awaiting: "bg-purple-100 text-purple-700",
  pending: "bg-gray-100 text-gray-500",
};

const KIND_DOT: Record<string, string> = {
  done: "bg-green-500",
  running: "bg-orange-500 animate-pulse",
  failed: "bg-red-500",
  awaiting: "bg-purple-500",
  pending: "bg-gray-300",
};

export function Badge({ state }: { state: string }) {
  const kind = stateKind(state);
  const label = STATE_LABELS[state.replace("TaskState.", "")] ?? state.replace("TaskState.", "");
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${KIND_CLASS[kind]}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${KIND_DOT[kind]}`} />
      {label}
    </span>
  );
}

export function StatusBadge({ status }: { status: "running" | "completed" | "failed" }) {
  const map = {
    running: { cls: "bg-orange-100 text-orange-700", text: "编排中" },
    completed: { cls: "bg-green-100 text-green-700", text: "已完成" },
    failed: { cls: "bg-red-100 text-red-700", text: "失败" },
  } as const;
  const m = map[status];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${m.cls}`}>
      {m.text}
    </span>
  );
}
