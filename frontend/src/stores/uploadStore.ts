import { create } from "zustand";
import type { SessionDocumentRead } from "../types/api";
import {
  displayDocumentName,
  fileKeyBasename,
  matchUploadFileKeys,
} from "../lib/fileUtils";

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
  fileKey?: string;
}

function mergeUploadFile(current: UploadFile, incoming: UploadFile): UploadFile {
  const preferred = incoming.size > current.size ? incoming : current;
  const other = preferred === current ? incoming : current;

  return {
    id: current.id,
    fileKey: current.fileKey ?? incoming.fileKey,
    name: preferred.name,
    size: preferred.size,
    status: preferred.status,
    error:
      preferred.status === "error"
        ? (preferred.error ?? other.error)
        : undefined,
  };
}

function collapseUploadFiles(files: UploadFile[]): UploadFile[] {
  const nextFiles: UploadFile[] = [];
  const indexByKey = new Map<string, number>();

  for (const file of files) {
    if (!file.fileKey) {
      nextFiles.push(file);
      continue;
    }

    const existingIndex = indexByKey.get(file.fileKey);
    if (existingIndex === undefined) {
      indexByKey.set(file.fileKey, nextFiles.length);
      nextFiles.push(file);
      continue;
    }

    const existing = nextFiles[existingIndex];
    if (existing) {
      nextFiles[existingIndex] = mergeUploadFile(existing, file);
    }
  }

  return nextFiles;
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
  reconcileUploadedFiles: (
    sessionId: string,
    entries: Array<{ id: string; name: string }>,
    fileKeys: string[],
  ) => void;
  setDocumentsFromApi: (
    sessionId: string,
    documents: SessionDocumentRead[],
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

  reconcileUploadedFiles: (sessionId, entries, fileKeys) =>
    set((state) => {
      const sessionFiles = state.filesBySession[sessionId];
      if (!sessionFiles) {
        return state;
      }

      const assignments = matchUploadFileKeys(entries, fileKeys);
      const entryIds = new Set(entries.map((entry) => entry.id));
      const assignedKeys = new Set(assignments.values());
      const nextFiles = sessionFiles.flatMap((file) => {
        if (!entryIds.has(file.id)) {
          return [file];
        }

        const fileKey = assignments.get(file.id);
        if (!fileKey) {
          return [];
        }

        return [
          {
            ...file,
            fileKey,
            status: "uploaded" as const,
            error: undefined,
          },
        ];
      });

      for (const fileKey of fileKeys) {
        if (
          assignedKeys.has(fileKey) ||
          nextFiles.some((file) => file.fileKey === fileKey)
        ) {
          continue;
        }

        nextFiles.push({
          id: fileKey,
          fileKey,
          name: displayDocumentName(fileKeyBasename(fileKey)),
          size: 0,
          status: "uploaded",
        });
      }

      return {
        filesBySession: {
          ...state.filesBySession,
          [sessionId]: collapseUploadFiles(nextFiles),
        },
      };
    }),

  setDocumentsFromApi: (sessionId, documents) =>
    set((state) => {
      const existing = state.filesBySession[sessionId] ?? [];
      const serverKeys = new Set(documents.map((document) => document.file_key));
      const seenKeys = new Set<string>();
      const nextFiles: UploadFile[] = [];

      for (const file of existing) {
        if (file.fileKey) {
          if (serverKeys.has(file.fileKey)) {
            seenKeys.add(file.fileKey);
          }
          nextFiles.push(file);
          continue;
        }

        if (
          file.status === "queued" ||
          file.status === "uploading" ||
          file.status === "error"
        ) {
          nextFiles.push(file);
        }
      }

      for (const document of documents) {
        if (seenKeys.has(document.file_key)) {
          continue;
        }

        nextFiles.push({
          id: document.file_key,
          fileKey: document.file_key,
          name: displayDocumentName(document.name),
          size: 0,
          status: "ready",
        });
      }

      return {
        filesBySession: {
          ...state.filesBySession,
          [sessionId]: collapseUploadFiles(nextFiles),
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
