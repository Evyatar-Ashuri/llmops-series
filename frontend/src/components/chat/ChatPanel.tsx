import { useChatStore } from "../../stores/chatStore";
import { EMPTY_CHAT_MESSAGES } from "../../lib/storeUtils";
import { formatSessionSidebarLabel } from "../../lib/sessionUtils";
import { MessageList } from "./MessageList";
import { ChatInput } from "./ChatInput";
import { EmptyState } from "../ui/EmptyState";
import { NewSessionButton } from "../session/NewSessionButton";

interface ChatPanelProps {
  sessionId: string | null;
}

export function ChatPanel({ sessionId }: ChatPanelProps) {
  const messages = useChatStore((state) =>
    sessionId
      ? (state.messagesBySession[sessionId] ?? EMPTY_CHAT_MESSAGES)
      : EMPTY_CHAT_MESSAGES,
  );
  const sessionMeta = useChatStore((state) =>
    sessionId ? state.sessionsById[sessionId] : undefined,
  );

  return (
    <section className="flex h-full max-h-full min-h-0 min-w-0 flex-col overflow-hidden rounded-xl border border-slate-800 bg-slate-900/40 p-4">
      <header className="mb-3 shrink-0 border-b border-slate-800 pb-3">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Chat
        </h2>
        {sessionId && sessionMeta ? (
          <p className="mt-1 truncate text-sm text-slate-300">
            {formatSessionSidebarLabel(
              sessionMeta.title,
              sessionMeta.documentCount,
            )}
          </p>
        ) : null}
      </header>

      {!sessionId ? (
        <div className="flex h-0 min-h-0 flex-1 flex-col items-center justify-center gap-4 overflow-y-auto">
          <EmptyState
            title="No active session"
            description="Create a new chat to upload documents and start asking questions."
          />
          <div className="w-full max-w-xs">
            <NewSessionButton />
          </div>
        </div>
      ) : (
        <>
          <MessageList messages={messages} />
          <ChatInput sessionId={sessionId} />
        </>
      )}
    </section>
  );
}
