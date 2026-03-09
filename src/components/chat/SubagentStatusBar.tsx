// OA-07 + NFR-R3: always render per-subagent status for every multi-agent request
import type { SubagentResult } from "@/types/api"

const STATUS_CLASSES: Record<string, string> = {
  pending: "text-neutral-400",
  running: "text-blue-500 animate-pulse",
  done:    "text-emerald-600",
  failed:  "text-red-500",
}

const STATUS_LABELS: Record<string, string> = {
  pending: "Waiting",
  running: "Running…",
  done:    "Done",
  failed:  "Failed",
}

interface SubagentStatusBarProps {
  results: SubagentResult[]
}

export default function SubagentStatusBar({ results }: SubagentStatusBarProps) {
  if (results.length === 0) return null

  return (
    <div className="flex flex-wrap gap-3 px-1 py-2 text-xs">
      {results.map((r) => (
        <div key={r.id} className="flex items-center gap-1.5">
          <span className={STATUS_CLASSES[r.status]}>
            {STATUS_LABELS[r.status]}
          </span>
          <span className="font-medium capitalize text-neutral-700">{r.id}</span>
          {r.summary && (
            <span className="text-neutral-400">— {r.summary}</span>
          )}
        </div>
      ))}
    </div>
  )
}
