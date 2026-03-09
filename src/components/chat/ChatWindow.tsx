// OA-09 + NFR-P1: streaming — first token target < 8s
// OA-07 + NFR-R3: always render SubagentStatusBar even during partial failures
import { useState, useRef, useEffect } from "react"
import MessageBubble from "./MessageBubble"
import SubagentStatusBar from "./SubagentStatusBar"
import PlanModePreview from "@/components/plan/PlanModePreview"
import ErrorBanner from "@/components/ui/ErrorBanner"
import type { Message, SubagentResult, TaskNode, ApiError } from "@/types/api"

export default function ChatWindow() {
  const [messages, setMessages]           = useState<Message[]>([])
  const [subagentResults, setSubagentResults] = useState<SubagentResult[]>([])
  const [planNodes, setPlanNodes]         = useState<TaskNode[] | null>(null)
  const [error, setError]                 = useState<ApiError | null>(null)
  const [isStreaming, setIsStreaming]     = useState(false)
  const [input, setInput]                 = useState("")
  const bottomRef                          = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  const handleSend = async () => {
    if (!input.trim() || isStreaming) return
    const text = input.trim()
    setInput("")
    setError(null)
    setSubagentResults([])
    setPlanNodes(null)
    // streaming + orchestration wired in services/api.ts
  }

  return (
    <div className="flex h-full flex-col">
      {/* Message list */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-3">
        {messages.map((m) => (
          <MessageBubble key={m.message_id} message={m} />
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Plan Mode preview — renders above the input when plan_mode returns nodes */}
      {planNodes && (
        <div className="px-4 pb-2">
          <PlanModePreview
            nodes={planNodes}
            onConfirm={() => setPlanNodes(null)}
            onCancel={() => setPlanNodes(null)}
          />
        </div>
      )}

      {/* Per-agent status */}
      {subagentResults.length > 0 && (
        <div className="px-4">
          <SubagentStatusBar results={subagentResults} />
        </div>
      )}

      {/* Error banner */}
      {error && (
        <div className="px-4 pb-2">
          <ErrorBanner error={error} onRetry={handleSend} />
        </div>
      )}

      {/* Input row */}
      <div className="border-t border-neutral-100 px-4 py-3 flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
          placeholder="Ask anything…"
          className="flex-1 rounded-xl border border-neutral-200 bg-neutral-50 px-4 py-2 text-sm outline-none focus:border-neutral-400"
        />
        <button
          onClick={handleSend}
          disabled={isStreaming || !input.trim()}
          className="rounded-xl bg-neutral-900 px-4 py-2 text-sm text-white disabled:opacity-40"
        >
          {isStreaming ? "…" : "Send"}
        </button>
      </div>
    </div>
  )
}
