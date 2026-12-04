import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { getSessionMessages } from "../api/sessions.api";
import { queryKeys } from "../lib/queryKeys";
import { useChatStore } from "../stores/chatStore";

export function useSessionMessages(sessionId: string | null) {
  const setMessagesForSession = useChatStore(
    (state) => state.setMessagesForSession,
  );

  const query = useQuery({
    queryKey: queryKeys.sessions.messages(sessionId ?? ""),
    queryFn: () => getSessionMessages(sessionId!),
    enabled: Boolean(sessionId),
    staleTime: 10_000,
  });

  useEffect(() => {
    if (!sessionId || !query.data?.messages) {
      return;
    }

    setMessagesForSession(sessionId, query.data.messages);
  }, [sessionId, query.data, setMessagesForSession]);

  return query;
}
