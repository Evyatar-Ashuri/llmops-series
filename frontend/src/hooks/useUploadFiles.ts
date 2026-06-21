import { useMutation } from "@tanstack/react-query";
import { uploadFiles } from "../api/upload.api";
import { ApiError } from "../api/client";
import { useUploadStore, type UploadFile } from "../stores/uploadStore";

export interface UploadFilesVariables {
  sessionId: string;
  files: File[];
}

interface UploadMutationContext {
  entries: UploadFile[];
}

export function useUploadFiles() {
  const addFiles = useUploadStore((state) => state.addFiles);
  const updateStatus = useUploadStore((state) => state.updateStatus);

  return useMutation({
    mutationFn: ({ sessionId, files }: UploadFilesVariables) =>
      uploadFiles({ sessionId, files }),

    onMutate: ({ sessionId, files }) => {
      const entries = addFiles(sessionId, files);
      for (const entry of entries) {
        updateStatus(sessionId, entry.id, "uploading");
      }
      return { entries } satisfies UploadMutationContext;
    },

    onSuccess: (_data, { sessionId }, context) => {
      for (const entry of context?.entries ?? []) {
        updateStatus(sessionId, entry.id, "processing");
      }
    },

    onError: (error, { sessionId }, context) => {
      const detail =
        error instanceof ApiError ? error.detail : "Upload failed";
      for (const entry of context?.entries ?? []) {
        updateStatus(sessionId, entry.id, "error", detail);
      }
    },
  });
}

export function getUploadError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.detail;
  }
  return "Upload failed";
}
