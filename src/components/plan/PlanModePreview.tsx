// OA-06 + NFR-U3: show full task graph before execution
// write ops MUST be visually distinct from reads — user must be able to cancel
import type { TaskNode } from "@/types/api"

interface PlanModePreviewProps {
  nodes: TaskNode[]
  onConfirm: () => void
  onCancel: () => void
}

export default function PlanModePreview({ nodes, onConfirm, onCancel }: PlanModePreviewProps) {
  const hasWrites = nodes.some((n) => n.op_type === "write")

  return (
    <div className="rounded-xl border border-neutral-200 bg-white p-4 shadow-sm">
      <p className="mb-3 text-sm font-semibold text-neutral-800">
        Review plan before executing
      </p>

      <ul className="mb-4 space-y-2">
        {nodes.map((node) => (
          <TaskNodeRow key={node.node_id} node={node} />
        ))}
      </ul>

      <div className="flex items-center gap-2">
        <button
          onClick={onConfirm}
          className="rounded-lg bg-neutral-900 px-4 py-2 text-sm text-white hover:bg-neutral-700"
        >
          Run
        </button>
        <button
          onClick={onCancel}
          className="rounded-lg border border-neutral-200 px-4 py-2 text-sm text-neutral-600 hover:bg-neutral-50"
        >
          Cancel
        </button>
        {hasWrites && (
          <p className="ml-auto text-xs text-amber-600">
            This plan includes write operations
          </p>
        )}
      </div>
    </div>
  )
}

function TaskNodeRow({ node }: { node: TaskNode }) {
  const isWrite = node.op_type === "write"
  return (
    <li
      className={`flex items-start gap-3 rounded-lg border px-3 py-2 text-xs
        ${isWrite
          ? "border-amber-200 bg-amber-50"
          : "border-neutral-100 bg-neutral-50"
        }`}
    >
      <span
        className={`mt-px shrink-0 rounded px-1.5 py-0.5 text-[10px] font-bold uppercase
          ${isWrite
            ? "bg-amber-100 text-amber-700"
            : "bg-neutral-200 text-neutral-500"
          }`}
      >
        {isWrite ? "write" : "read"}
      </span>
      <span className="text-neutral-700">
        <span className="font-medium capitalize">{node.subagent}</span>
        {" — "}
        {node.description}
      </span>
    </li>
  )
}
