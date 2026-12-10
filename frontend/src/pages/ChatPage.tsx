import { useEffect, useRef } from "react";
import { useParams } from "react-router-dom";
import { useChatStore } from "../stores/chatStore";
import { useSessionMessages } from "../hooks/useSessionMessages";
import { useSessionsList } from "../hooks/useSessionsList";
import { SessionSidebar } from "../components/session/SessionSidebar";
import { ChatPanel } from "../components/chat/ChatPanel";
import { UploadPanel } from "../components/upload/UploadPanel";

export function ChatPage() {
  const { sessionId } = useParams<{ sessionId?: string }>();
  const registerSession = useChatStore((state) => state.registerSession);
  const setActiveSessionId = useChatStore((state) => state.setActiveSessionId);
  const registeredSessionRef = useRef<string | null>(null);

  useSessionsList();
  useSessionMessages(sessionId ?? null);

  useEffect(() => {
    setActiveSessionId(sessionId ?? null);
  }, [sessionId, setActiveSessionId]);

  useEffect(() => {
    if (!sessionId || registeredSessionRef.current === sessionId) {
      return;
    }

    registeredSessionRef.current = sessionId;
    registerSession(sessionId);
  }, [sessionId, registerSession]);

  return (
    <div className="grid h-0 min-h-0 w-full min-w-0 flex-1 grid-cols-1 grid-rows-[minmax(0,1fr)_minmax(0,1fr)_minmax(0,1fr)] gap-4 overflow-hidden lg:grid-cols-[220px_minmax(0,1fr)_260px] lg:grid-rows-[minmax(0,1fr)]">
      <SessionSidebar activeSessionId={sessionId ?? null} />
      <ChatPanel sessionId={sessionId ?? null} />
      <UploadPanel sessionId={sessionId ?? null} />
    </div>
  );
}
