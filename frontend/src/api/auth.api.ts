import type { UserRead } from "../types/api";
import { apiFetch } from "./client";

export function getCurrentUser(): Promise<UserRead> {
  return apiFetch<UserRead>("/auth/google/me");
}
