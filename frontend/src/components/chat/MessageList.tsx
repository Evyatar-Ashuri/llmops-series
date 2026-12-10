import { useEffect, useRef } from "react";
import type { ChatMessage } from "../../stores/chatStore";
import { MessageBubble } from "./MessageBubble";
import { EmptyState } from "../ui/EmptyState";

interface MessageListProps {
  messages: ChatMessage[];
}

export function MessageList({ messages }: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (messages.length === 0) {
    return (
      <EmptyState
        title="No messages yet"
        description="Upload documents and ask a question about their content."
      />
    );
  }

  return (
    <div className="h-0 min-h-0 flex-1 space-y-4 overflow-y-auto px-1 py-2">
      {messages.map((message) => (
        <MessageBubble key={message.id} message={message} />
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
