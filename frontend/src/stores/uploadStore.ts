import { create } from "zustand";

export interface UploadFile {
  id: string;
  name: string;
  size: number;
  status: "queued" | "uploading" | "processing" | "done" | "error";
  error?: string;
}

interface UploadState {
  filesBySession: Record<string, UploadFile[]>;
  addFiles: (sessionId: string, files: File[]) => UploadFile[];
  updateStatus: (
    sessionId: string,
    fileId: string,
    status: UploadFile["status"],
    error?: string,
  ) => void;
  clearSession: (sessionId: string) => void;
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

  clearSession: (sessionId) =>
    set((state) => {
      const { [sessionId]: _removed, ...filesBySession } = state.filesBySession;
      return { filesBySession };
    }),
}));
