import { useMutation } from "@tanstack/react-query";
import { sendMessage } from "../api/chat.api";
import type { ChatRequest } from "../types/api";
import { ApiError } from "../api/client";
import { useChatStore } from "../stores/chatStore";

export function useSendMessage(sessionId: string) {
  const appendMessage = useChatStore((state) => state.appendMessage);
  const markLastUserMessageSent = useChatStore(
    (state) => state.markLastUserMessageSent,
  );
  const markLastUserMessageError = useChatStore(
    (state) => state.markLastUserMessageError,
  );

  return useMutation({
    mutationFn: (payload: ChatRequest) => sendMessage(payload),

    onMutate: (payload) => {
      appendMessage(sessionId, {
        role: "user",
        content: payload.message,
        status: "pending",
      });
    },

    onSuccess: (data) => {
      markLastUserMessageSent(sessionId);
      appendMessage(sessionId, {
        role: "assistant",
        content: data.answer,
        status: "sent",
      });
    },

    onError: () => {
      markLastUserMessageError(sessionId);
    },
  });
}

export function getSendMessageError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.detail;
  }
  return "Failed to send message";
}
