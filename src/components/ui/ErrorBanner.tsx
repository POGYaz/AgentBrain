// NFR-U2 + SRS §6.3: always show error_message, never raw exception
// retryable flag controls whether the retry button renders
import type { ApiError } from "@/types/api"

interface ErrorBannerProps {
  error: ApiError
  onRetry?: () => void
}

export default function ErrorBanner({ error, onRetry }: ErrorBannerProps) {
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
      <p>{error.error_message}</p>
      {error.subagent && (
        <p className="mt-0.5 text-xs text-red-400">
          Agent: {error.subagent}
        </p>
      )}
      {error.retryable && onRetry && (
        <button
          onClick={onRetry}
          className="mt-2 text-xs font-medium text-red-600 underline hover:text-red-800"
        >
          Try again
        </button>
      )}
    </div>
  )
}
