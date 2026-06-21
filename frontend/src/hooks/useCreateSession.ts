import { useMutation } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { createSession } from "../api/sessions.api";
import { ApiError } from "../api/client";
import { useChatStore } from "../stores/chatStore";

export function useCreateSession() {
  const navigate = useNavigate();
  const registerSession = useChatStore((state) => state.registerSession);

  return useMutation({
    mutationFn: createSession,
    onSuccess: (data) => {
      registerSession(data.id);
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
