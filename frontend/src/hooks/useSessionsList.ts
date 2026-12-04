import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { listSessions } from "../api/sessions.api";
import { queryKeys } from "../lib/queryKeys";
import { useChatStore } from "../stores/chatStore";

export function useSessionsList() {
  const hydrateSessions = useChatStore((state) => state.hydrateSessions);

  const query = useQuery({
    queryKey: queryKeys.sessions.all,
    queryFn: listSessions,
    staleTime: 30_000,
  });

  useEffect(() => {
    if (query.data?.sessions) {
      hydrateSessions(query.data.sessions);
    }
  }, [query.data, hydrateSessions]);

  return query;
}
