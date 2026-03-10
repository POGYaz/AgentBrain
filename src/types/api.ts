// SRS §6.1 — ChatRequest / ChatResponse field names are exact contract
export interface ChatRequest {
  session_id: string
  message: string          // max 4096 chars
  language: "en" | "ar" | "auto"
  plan_mode: boolean
  stream: boolean
}

// SRS §5.1 TaskNode — status values
export type NodeStatus = "pending" | "running" | "done" | "failed"
export type NodeOpType = "read" | "write"

export interface TaskNode {
  node_id: string
  subagent: "calendar" | "email" | "notion" | "github" | "research"
  tool_call: string
  op_type: NodeOpType
  description: string
  status: NodeStatus
}

// SRS §6.1 — SubagentResult
export interface SubagentResult {
  id: string
  status: NodeStatus
  summary: string | null
}

// SRS §6.1 — ChatResponse
export interface ChatResponse {
  session_id: string
  message_id: string
  content: string
  task_graph: { nodes: TaskNode[]; edges: { source: string; target: string }[] } | null
  subagent_results: SubagentResult[]
  audit_entries: string[]
  error: ApiError | null
}

// SRS §6.3 — Error contract
export interface ApiError {
  error_code: "auth_failure" | "rate_limit" | "not_found" | "timeout" | "budget_exceeded" | "internal_error"
  error_message: string
  subagent: string | null
  retryable: boolean
}

// SRS §5.1 — Message entity
export interface Message {
  message_id: string
  session_id: string
  role: "user" | "assistant"
  content: string
  language: "en" | "ar"
  timestamp: string
}
