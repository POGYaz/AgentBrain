/**
 * Session API — POST /api/v1/sessions (SRS §6.2)
 */
const SESSIONS_URL = "/api/v1/sessions"

export interface SessionCreateResponse {
  session_id: string
  access_token: string
  refresh_token: string
  expires_in: number
}

export async function createSession(baseUrl = ""): Promise<SessionCreateResponse> {
  const res = await fetch(`${baseUrl}${SESSIONS_URL}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error((err as { error_message?: string }).error_message ?? "Failed to create session")
  }
  return res.json() as Promise<SessionCreateResponse>
}
