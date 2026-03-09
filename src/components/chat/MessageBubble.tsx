// NFR-U1: Arabic RTL support — per-message direction detection
// OA-01: system accepts English and Arabic input without degradation
import type { Message } from "@/types/api"

const isArabic = (text: string) => /[\u0600-\u06FF]/.test(text)

interface MessageBubbleProps {
  message: Message
}

export default function MessageBubble({ message }: MessageBubbleProps) {
  const arabic = isArabic(message.content)
  const isUser = message.role === "user"

  return (
    <div
      dir={arabic ? "rtl" : "ltr"}
      className={`flex ${isUser ? "justify-end" : "justify-start"}`}
    >
      <div
        className={`max-w-[75%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed
          ${isUser
            ? "bg-neutral-900 text-white"
            : "bg-neutral-100 text-neutral-900"
          }
          ${arabic ? "font-arabic text-right" : "text-left"}
        `}
      >
        {message.content}
      </div>
    </div>
  )
}
