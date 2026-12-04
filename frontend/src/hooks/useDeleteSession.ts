import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { deleteSession } from "../api/sessions.api";
import { ApiError } from "../api/client";
import { queryKeys } from "../lib/queryKeys";
import { useChatStore } from "../stores/chatStore";
import { useUploadStore } from "../stores/uploadStore";

export function useDeleteSession() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const clearChatSession = useChatStore((state) => state.clearSession);
  const clearUploadSession = useUploadStore((state) => state.clearSession);

  return useMutation({
    mutationFn: deleteSession,
    onSuccess: (_data, sessionId) => {
      const { sessionIds, activeSessionId } = useChatStore.getState();

      clearChatSession(sessionId);
      clearUploadSession(sessionId);
      queryClient.invalidateQueries({ queryKey: queryKeys.sessions.all });
      queryClient.removeQueries({
        queryKey: queryKeys.sessions.messages(sessionId),
      });
      queryClient.removeQueries({
        queryKey: queryKeys.sessions.documents(sessionId),
      });
      queryClient.removeQueries({
        queryKey: queryKeys.sessions.ingestionStatus(sessionId),
      });

      if (activeSessionId !== sessionId) {
        return;
      }

      const remainingSessionIds = sessionIds.filter((id) => id !== sessionId);
      if (remainingSessionIds.length > 0) {
        navigate(`/chat/${remainingSessionIds[0]}`);
        return;
      }

      navigate("/chat");
    },
  });
}

export function getDeleteSessionError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.detail;
  }

  return "Failed to delete session";
}
