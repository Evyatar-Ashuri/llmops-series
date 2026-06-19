import type { HealthResponse } from "../types/api";
import { apiFetch } from "./client";

export function healthCheck(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>("/health");
}
