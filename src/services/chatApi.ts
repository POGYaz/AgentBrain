/**
 * Chat API — POST /api/v1/chat (SRS §6.1)
 * Supports plan_mode and stream. Uses session_id and Bearer JWT from env/caller.
 */
import type { ChatRequest, ChatResponse } from "@/types/api"

const CHAT_URL = "/api/v1/chat"

export interface ChatApiOptions {
  baseUrl?: string
  getToken: () => string | null
}

function getHeaders(getToken: () => string | null): HeadersInit {
  const token = getToken()
  const headers: HeadersInit = {
    "Content-Type": "application/json",
  }
  if (token) headers["Authorization"] = `Bearer ${token}`
  return headers
}

/**
 * Non-streaming: one POST, returns full ChatResponse.
 */
export async function sendChat(
  request: Omit<ChatRequest, "stream"> & { stream?: false },
  options: ChatApiOptions
): Promise<ChatResponse> {
  const { baseUrl = "", getToken } = options
  const body: ChatRequest = {
    ...request,
    stream: false,
  }
  const res = await fetch(`${baseUrl}${CHAT_URL}`, {
    method: "POST",
    headers: getHeaders(getToken),
    body: JSON.stringify(body),
  })
  const data = await res.json()
  if (!res.ok) {
    return {
      session_id: request.session_id,
      message_id: "",
      content: "",
      task_graph: null,
      subagent_results: [],
      audit_entries: [],
      error: {
        error_code: (data.error_code as ChatResponse["error"]["error_code"]) ?? "internal_error",
        error_message: data.error_message ?? "Request failed",
        subagent: data.subagent ?? null,
        retryable: data.retryable ?? false,
      },
    }
  }
  return data as ChatResponse
}

export interface SendChatStreamOptions extends ChatApiOptions {
  /** Called for each streamed content chunk (SRS §2.4 flow 8 → UI). */
  onDelta?: (chunk: string) => void
}

/**
 * Streaming: POST with stream: true, yields NDJSON chunks then final done payload.
 * When onDelta is provided, content is pushed to the UI as it arrives (streaming on).
 */
export async function sendChatStream(
  request: Omit<ChatRequest, "stream"> & { stream: true },
  options: SendChatStreamOptions
): Promise<ChatResponse> {
  const { baseUrl = "", getToken, onDelta } = options
  const body: ChatRequest = {
    ...request,
    stream: true,
  }
  const res = await fetch(`${baseUrl}${CHAT_URL}`, {
    method: "POST",
    headers: getHeaders(getToken),
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    return {
      session_id: request.session_id,
      message_id: "",
      content: "",
      task_graph: null,
      subagent_results: [],
      audit_entries: [],
      error: {
        error_code: (data.error_code as ChatResponse["error"]["error_code"]) ?? "internal_error",
        error_message: data.error_message ?? "Request failed",
        subagent: data.subagent ?? null,
        retryable: data.retryable ?? false,
      },
    }
  }
  const reader = res.body?.getReader()
  const decoder = new TextDecoder()
  let content = ""
  let taskGraph: ChatResponse["task_graph"] = null
  let subagentResults: ChatResponse["subagent_results"] = []
  let auditEntries: ChatResponse["audit_entries"] = []
  let messageId = ""
  let error: ChatResponse["error"] = null

  if (reader) {
    let buffer = ""
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split("\n")
      buffer = lines.pop() ?? ""
      for (const line of lines) {
        if (!line.trim()) continue
        try {
          const payload = JSON.parse(line) as {
            type?: string
            content?: string
            message_id?: string
            task_graph?: ChatResponse["task_graph"]
            subagent_results?: ChatResponse["subagent_results"]
            error?: ChatResponse["error"]
          }
          if (payload.type === "delta" && typeof payload.content === "string") {
            content += payload.content
            onDelta?.(payload.content)
          }
          if (payload.type === "done") {
            messageId = payload.message_id ?? messageId
            if (payload.task_graph) taskGraph = payload.task_graph
            if (payload.subagent_results) subagentResults = payload.subagent_results ?? []
            if ((payload as { audit_entries?: string[] }).audit_entries) {
              auditEntries = (payload as { audit_entries?: string[] }).audit_entries ?? []
            }
            if (payload.error) error = payload.error
            if (typeof payload.content === "string") content = payload.content
          }
        } catch {
          // skip malformed line
        }
      }
    }
  }

  return {
    session_id: request.session_id,
    message_id: messageId,
    content,
    task_graph: taskGraph,
    subagent_results: subagentResults,
    audit_entries: auditEntries,
    error,
  }
}
