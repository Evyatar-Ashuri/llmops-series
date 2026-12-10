import { useMutation, useQueryClient } from "@tanstack/react-query";
import { uploadFiles } from "../api/upload.api";
import { ApiError } from "../api/client";
import { queryKeys } from "../lib/queryKeys";
import { useUploadStore, type UploadFile } from "../stores/uploadStore";

export interface UploadFilesVariables {
  sessionId: string;
  files: File[];
}

interface UploadMutationContext {
  entries: UploadFile[];
}

export function useUploadFiles() {
  const queryClient = useQueryClient();
  const addFiles = useUploadStore((state) => state.addFiles);
  const updateStatus = useUploadStore((state) => state.updateStatus);
  const reconcileUploadedFiles = useUploadStore(
    (state) => state.reconcileUploadedFiles,
  );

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

    onSuccess: (data, { sessionId }, context) => {
      reconcileUploadedFiles(
        sessionId,
        context?.entries ?? [],
        data.file_keys,
      );
      queryClient.invalidateQueries({ queryKey: queryKeys.sessions.all });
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
