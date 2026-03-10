// SRS §2.4 Data Flow: session on load → message to /api/v1/chat → plan_mode toggle → streaming on
// OA-09: streaming; OA-06: Plan Mode; NFR-U1 RTL; NFR-U2 human-readable errors
import { useState, useRef, useEffect } from "react"
import MessageBubble from "./MessageBubble"
import SubagentStatusBar from "./SubagentStatusBar"
import PlanModePreview from "@/components/plan/PlanModePreview"
import ErrorBanner from "@/components/ui/ErrorBanner"
import { sendChat, sendChatStream } from "@/services/chatApi"
import type { Message, SubagentResult, TaskNode, ApiError } from "@/types/api"

const STREAMING_PLACEHOLDER_ID = "__streaming__"
const isArabic = (text: string) => /[\u0600-\u06FF]/.test(text)

function newUserMessage(sessionId: string, content: string): Message {
  return {
    message_id: crypto.randomUUID(),
    session_id: sessionId,
    role: "user",
    content,
    language: "en",
    timestamp: new Date().toISOString(),
  }
}

function newAssistantMessage(sessionId: string, messageId: string, content: string): Message {
  return {
    message_id: messageId,
    session_id: sessionId,
    role: "assistant",
    content,
    language: "en",
    timestamp: new Date().toISOString(),
  }
}

export interface ChatWindowProps {
  sessionId: string
  getToken: () => string | null
  apiBaseUrl?: string
}

export default function ChatWindow({ sessionId, getToken, apiBaseUrl }: ChatWindowProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [subagentResults, setSubagentResults] = useState<SubagentResult[]>([])
  const [planNodes, setPlanNodes] = useState<TaskNode[] | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const [isStreaming, setIsStreaming] = useState(false)
  const [input, setInput] = useState("")
  const [planMode, setPlanMode] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, planNodes])

  const handleSend = async () => {
    if (!input.trim() || isStreaming || !sessionId) return
    const text = input.trim()
    setInput("")
    setError(null)
    setSubagentResults([])
    setPlanNodes(null)

    const userMsg = newUserMessage(sessionId, text)
    setMessages((prev) => [...prev, userMsg])
    setIsStreaming(true)

    const options = { getToken, baseUrl: apiBaseUrl }
    try {
      if (planMode) {
        const res = await sendChat(
          { session_id: sessionId, message: text, language: "auto", plan_mode: true, stream: false },
          options
        )
        if (res.error) {
          setError(res.error)
        } else if (res.task_graph?.nodes?.length) {
          setPlanNodes(res.task_graph.nodes)
        } else {
          setMessages((prev) => [
            ...prev,
            newAssistantMessage(sessionId, res.message_id, res.content || "Plan ready. No task graph returned.")
          ])
        }
      } else {
        // §2.4 streaming on: show assistant message and append content as deltas arrive
        const streamingMsg = newAssistantMessage(sessionId, STREAMING_PLACEHOLDER_ID, "")
        setMessages((prev) => [...prev, streamingMsg])
        const res = await sendChatStream(
          { session_id: sessionId, message: text, language: "auto", plan_mode: false, stream: true },
          {
            ...options,
            onDelta: (chunk) => {
              setMessages((prev) =>
                prev.map((m) =>
                  m.message_id === STREAMING_PLACEHOLDER_ID
                    ? { ...m, content: m.content + chunk }
                    : m
                )
              )
            }
          }
        )
        if (res.error) {
          setError(res.error)
          setMessages((prev) => prev.filter((m) => m.message_id !== STREAMING_PLACEHOLDER_ID))
        } else {
          setSubagentResults(res.subagent_results ?? [])
          setMessages((prev) =>
            prev.map((m) =>
              m.message_id === STREAMING_PLACEHOLDER_ID
                ? newAssistantMessage(sessionId, res.message_id || STREAMING_PLACEHOLDER_ID, res.content || m.content)
                : m
            )
          )
        }
      }
    } catch (e) {
      setError({
        error_code: "internal_error",
        error_message: e instanceof Error ? e.message : "Something went wrong",
        subagent: null,
        retryable: true
      })
    } finally {
      setIsStreaming(false)
    }
  }

  const handleConfirmPlan = () => {
    setPlanNodes(null)
  }

  const handleCancelPlan = () => {
    setPlanNodes(null)
  }

  return (
    <div className="flex h-full flex-col bg-white">
      {/* Message list */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-3">
        {messages.map((m) => (
          <MessageBubble key={m.message_id} message={m} />
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Plan Mode preview — OA-06, NFR-U3: task graph before executing */}
      {planNodes && planNodes.length > 0 && (
        <div className="shrink-0 border-t border-neutral-100 px-4 py-3">
          <PlanModePreview
            nodes={planNodes}
            onConfirm={handleConfirmPlan}
            onCancel={handleCancelPlan}
          />
        </div>
      )}

      {/* Per-agent status */}
      {subagentResults.length > 0 && (
        <div className="shrink-0 px-4 py-2 border-t border-neutral-100">
          <SubagentStatusBar results={subagentResults} />
        </div>
      )}

      {/* Error banner — NFR-U2: human-readable, no raw stack traces */}
      {error && (
        <div className="shrink-0 px-4 pb-2">
          <ErrorBanner error={error} onRetry={handleSend} />
        </div>
      )}

      {/* Plan Mode toggle + input row */}
      <div className="shrink-0 border-t border-neutral-200 bg-neutral-50/80 px-4 py-3">
        <div className="mb-2 flex items-center gap-2">
          <label className="flex cursor-pointer items-center gap-2 text-sm text-neutral-600">
            <input
              type="checkbox"
              checked={planMode}
              onChange={(e) => setPlanMode(e.target.checked)}
              className="h-4 w-4 rounded border-neutral-300 text-neutral-900 focus:ring-neutral-400"
            />
            <span>Plan Mode</span>
          </label>
          {planMode && (
            <span className="text-xs text-amber-600">
              Show task graph only (no execution)
            </span>
          )}
        </div>
        <div className="flex gap-2">
          <input
            value={input}
            dir={isArabic(input) ? "rtl" : "ltr"}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
            placeholder={isArabic(input) ? "اكتب رسالتك…" : "Ask anything…"}
            className="flex-1 rounded-xl border border-neutral-200 bg-white px-4 py-2.5 text-sm outline-none focus:border-neutral-400 focus:ring-1 focus:ring-neutral-400"
            disabled={isStreaming}
          />
          <button
            type="button"
            onClick={handleSend}
            disabled={isStreaming || !input.trim()}
            className="rounded-xl bg-neutral-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-neutral-800 disabled:opacity-40 disabled:hover:bg-neutral-900"
          >
            {isStreaming ? "…" : "Send"}
          </button>
        </div>
      </div>
    </div>
  )
}
