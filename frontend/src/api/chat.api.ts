import type { ChatRequest, ChatResponse } from "../types/api";
import { apiFetch } from "./client";

export function sendMessage(payload: ChatRequest): Promise<ChatResponse> {
  return apiFetch<ChatResponse>("/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
