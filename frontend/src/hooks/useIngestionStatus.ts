import { useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getIngestionStatus,
  getSessionDocuments,
} from "../api/sessions.api";
import { queryKeys } from "../lib/queryKeys";
import { useUploadStore } from "../stores/uploadStore";

export function useSessionDocuments(sessionId: string | null) {
  const setDocumentsFromApi = useUploadStore(
    (state) => state.setDocumentsFromApi,
  );

  const query = useQuery({
    queryKey: queryKeys.sessions.documents(sessionId ?? ""),
    queryFn: () => getSessionDocuments(sessionId!),
    enabled: Boolean(sessionId),
    staleTime: 30_000,
  });

  useEffect(() => {
    if (!sessionId || !query.data?.documents) {
      return;
    }

    setDocumentsFromApi(sessionId, query.data.documents);
  }, [sessionId, query.data, setDocumentsFromApi]);

  return query;
}

export function useIngestionStatus(
  sessionId: string | null,
  shouldPoll: boolean,
) {
  const queryClient = useQueryClient();
  const setSessionFileStatus = useUploadStore(
    (state) => state.setSessionFileStatus,
  );

  const query = useQuery({
    queryKey: queryKeys.sessions.ingestionStatus(sessionId ?? ""),
    queryFn: () => getIngestionStatus(sessionId!),
    enabled: Boolean(sessionId) && shouldPoll,
    refetchInterval: shouldPoll ? 2000 : false,
  });

  useEffect(() => {
    if (!sessionId || !query.data) {
      return;
    }

    if (query.data.status === "processing") {
      setSessionFileStatus(sessionId, "processing");
      return;
    }

    if (query.data.status === "ready" || query.data.ready_for_chat) {
      setSessionFileStatus(sessionId, "ready");
      queryClient.invalidateQueries({ queryKey: queryKeys.sessions.all });
      return;
    }

    if (query.data.status === "failed") {
      setSessionFileStatus(sessionId, "error", "Document processing failed");
    }
  }, [sessionId, query.data, queryClient, setSessionFileStatus]);

  return query;
}
