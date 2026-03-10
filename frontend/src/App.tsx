// SRS §2.4 Data Flow: session on first load → token for /api/v1/chat
import { useEffect, useState } from "react"
import ChatWindow from "@/components/chat/ChatWindow"
import { createSession } from "@/services/sessionApi"

const API_BASE = "" // Vite proxy forwards /api to backend (e.g. http://127.0.0.1:8000)

export default function App() {
  const [sessionId, setSessionId] = useState<string>("")
  const [token, setToken] = useState<string | null>(null)
  const [sessionError, setSessionError] = useState<string | null>(null)

  useEffect(() => {
    createSession(API_BASE)
      .then(({ session_id, access_token }) => {
        setSessionId(session_id)
        setToken(access_token)
        setSessionError(null)
      })
      .catch((e) => {
        setSessionError(e instanceof Error ? e.message : "Failed to start session")
      })
  }, [])

  if (sessionError) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-neutral-100 p-4">
        <div className="rounded-xl border border-red-200 bg-red-50 px-6 py-4 text-sm text-red-700">
          <p className="font-medium">Could not start session</p>
          <p className="mt-1">{sessionError}</p>
          <p className="mt-2 text-xs text-red-600">Ensure the backend is running (e.g. uvicorn main:app).</p>
        </div>
      </div>
    )
  }

  if (!sessionId) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-neutral-100">
        <p className="text-sm text-neutral-500">Loading…</p>
      </div>
    )
  }

  return (
    <div className="h-screen w-full">
      <ChatWindow
        sessionId={sessionId}
        getToken={() => token}
        apiBaseUrl={API_BASE}
      />
    </div>
  )
}
