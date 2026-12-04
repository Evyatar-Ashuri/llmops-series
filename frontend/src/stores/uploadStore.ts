import { create } from "zustand";

export type UploadFileStatus =
  | "queued"
  | "uploading"
  | "uploaded"
  | "processing"
  | "ready"
  | "error";

export interface UploadFile {
  id: string;
  name: string;
  size: number;
  status: UploadFileStatus;
  error?: string;
}

interface UploadState {
  filesBySession: Record<string, UploadFile[]>;
  addFiles: (sessionId: string, files: File[]) => UploadFile[];
  updateStatus: (
    sessionId: string,
    fileId: string,
    status: UploadFileStatus,
    error?: string,
  ) => void;
  setSessionFileStatus: (
    sessionId: string,
    status: UploadFileStatus,
    error?: string,
  ) => void;
  setDocumentsFromApi: (
    sessionId: string,
    documents: Array<{ file_key: string; name: string }>,
  ) => void;
  clearSession: (sessionId: string) => void;
  reset: () => void;
}

export const useUploadStore = create<UploadState>((set) => ({
  filesBySession: {},

  addFiles: (sessionId, files) => {
    const nextFiles = files.map((file) => ({
      id: crypto.randomUUID(),
      name: file.name,
      size: file.size,
      status: "queued" as const,
    }));

    set((state) => {
      const existing = state.filesBySession[sessionId] ?? [];
      return {
        filesBySession: {
          ...state.filesBySession,
          [sessionId]: [...existing, ...nextFiles],
        },
      };
    });

    return nextFiles;
  },

  updateStatus: (sessionId, fileId, status, error) =>
    set((state) => {
      const sessionFiles = state.filesBySession[sessionId];
      if (!sessionFiles) {
        return state;
      }

      return {
        filesBySession: {
          ...state.filesBySession,
          [sessionId]: sessionFiles.map((file) =>
            file.id === fileId ? { ...file, status, error } : file,
          ),
        },
      };
    }),

  setSessionFileStatus: (sessionId, status, error) =>
    set((state) => {
      const sessionFiles = state.filesBySession[sessionId];
      if (!sessionFiles?.length) {
        return state;
      }

      return {
        filesBySession: {
          ...state.filesBySession,
          [sessionId]: sessionFiles.map((file) =>
            file.status === "error"
              ? file
              : { ...file, status, error: error ?? file.error },
          ),
        },
      };
    }),

  setDocumentsFromApi: (sessionId, documents) =>
    set((state) => {
      const existing = state.filesBySession[sessionId] ?? [];
      const existingByName = new Map(existing.map((file) => [file.name, file]));

      for (const document of documents) {
        const current = existingByName.get(document.name);
        if (current) {
          existingByName.set(document.name, {
            ...current,
            status: "ready",
            error: undefined,
          });
          continue;
        }

        existingByName.set(document.name, {
          id: crypto.randomUUID(),
          name: document.name,
          size: 0,
          status: "ready",
        });
      }

      return {
        filesBySession: {
          ...state.filesBySession,
          [sessionId]: Array.from(existingByName.values()),
        },
      };
    }),

  clearSession: (sessionId) =>
    set((state) => {
      const { [sessionId]: _removed, ...filesBySession } = state.filesBySession;
      return { filesBySession };
    }),

  reset: () => set({ filesBySession: {} }),
}));
