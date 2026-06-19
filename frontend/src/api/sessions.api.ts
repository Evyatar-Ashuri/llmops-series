import type { SessionCreateResponse } from "../types/api";
import { apiFetch } from "./client";

export function createSession(): Promise<SessionCreateResponse> {
  return apiFetch<SessionCreateResponse>("/sessions", {
    method: "POST",
  });
}
