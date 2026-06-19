import type { UploadResponse } from "../types/api";
import { apiFetch } from "./client";

export interface UploadFilesPayload {
  sessionId: string;
  files: File[];
}

export function uploadFiles({
  sessionId,
  files,
}: UploadFilesPayload): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("session_id", sessionId);

  for (const file of files) {
    formData.append("files", file);
  }

  return apiFetch<UploadResponse>("/upload", {
    method: "POST",
    body: formData,
  });
}
