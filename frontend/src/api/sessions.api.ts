import type {
  SessionDocumentsResponse,
  SessionIngestionStatusResponse,
  SessionListResponse,
  SessionMessagesResponse,
  SessionCreateResponse,
} from "../types/api";
import { apiFetch } from "./client";

export function createSession(): Promise<SessionCreateResponse> {
  return apiFetch<SessionCreateResponse>("/sessions", {
    method: "POST",
  });
}

export function listSessions(): Promise<SessionListResponse> {
  return apiFetch<SessionListResponse>("/sessions");
}

export function getSessionMessages(
  sessionId: string,
): Promise<SessionMessagesResponse> {
  return apiFetch<SessionMessagesResponse>(`/sessions/${sessionId}/messages`);
}

export function getSessionDocuments(
  sessionId: string,
): Promise<SessionDocumentsResponse> {
  return apiFetch<SessionDocumentsResponse>(`/sessions/${sessionId}/documents`);
}

export function getIngestionStatus(
  sessionId: string,
): Promise<SessionIngestionStatusResponse> {
  return apiFetch<SessionIngestionStatusResponse>(
    `/sessions/${sessionId}/ingestion-status`,
  );
}

export function deleteSession(sessionId: string): Promise<void> {
  return apiFetch<void>(`/sessions/${sessionId}`, {
    method: "DELETE",
  });
}
