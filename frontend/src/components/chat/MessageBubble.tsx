import type { ChatMessage } from "../../stores/chatStore";

interface MessageBubbleProps {
  message: ChatMessage;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user";

  return (
    <div
      className={`flex ${isUser ? "justify-end" : "justify-start"}`}
    >
      <div
        dir="auto"
        className={[
          "max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed",
          isUser
            ? "rounded-br-md bg-sky-500/20 text-slate-100"
            : "rounded-bl-md border border-slate-800 bg-slate-900/80 text-slate-200",
          message.status === "pending" ? "opacity-70" : "",
          message.status === "error" ? "border border-red-500/40" : "",
        ].join(" ")}
      >
        <p className="mb-1 text-xs font-medium text-slate-500">
          {isUser ? "You" : "Assistant"}
          {message.status === "pending" ? " · sending..." : null}
          {message.status === "error" ? " · failed" : null}
        </p>
        <p className="whitespace-pre-wrap">{message.content}</p>
      </div>
    </div>
  );
}
