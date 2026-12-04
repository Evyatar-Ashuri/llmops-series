import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { createSession } from "../api/sessions.api";
import { ApiError } from "../api/client";
import { queryKeys } from "../lib/queryKeys";
import { useChatStore } from "../stores/chatStore";

export function useCreateSession() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const upsertSession = useChatStore((state) => state.upsertSession);

  return useMutation({
    mutationFn: createSession,
    onSuccess: (data) => {
      upsertSession({
        id: data.id,
        title: data.title,
        created_at: data.created_at,
        updated_at: data.updated_at,
        ingestion_status: "idle",
        ready_for_chat: false,
        document_count: 0,
      });
      queryClient.invalidateQueries({ queryKey: queryKeys.sessions.all });
      navigate(`/chat/${data.id}`);
    },
  });
}

export function getCreateSessionError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.detail;
  }
  return "Failed to create session";
}
