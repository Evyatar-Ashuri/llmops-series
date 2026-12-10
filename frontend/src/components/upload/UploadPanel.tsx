import { useEffect } from "react";
import { useUploadStore } from "../../stores/uploadStore";
import { EMPTY_UPLOAD_FILES } from "../../lib/storeUtils";
import {
  getUploadError,
  useUploadFiles,
} from "../../hooks/useUploadFiles";
import {
  useIngestionStatus,
  useSessionDocuments,
} from "../../hooks/useIngestionStatus";
import { useChatStore } from "../../stores/chatStore";
import { ErrorMessage } from "../ui/ErrorMessage";
import { FileDropzone } from "./FileDropzone";
import { UploadProgressList } from "./UploadProgressList";

interface UploadPanelProps {
  sessionId: string | null;
}

export function UploadPanel({ sessionId }: UploadPanelProps) {
  const files = useUploadStore((state) =>
    sessionId
      ? (state.filesBySession[sessionId] ?? EMPTY_UPLOAD_FILES)
      : EMPTY_UPLOAD_FILES,
  );
  const readyForChat = useChatStore((state) =>
    sessionId ? (state.sessionsById[sessionId]?.readyForChat ?? false) : false,
  );
  const setSessionFileStatus = useUploadStore(
    (state) => state.setSessionFileStatus,
  );
  const { mutate, isPending, isError, error } = useUploadFiles();

  useSessionDocuments(sessionId);

  const shouldPollIngestion = files.some((file) =>
    ["uploaded", "processing"].includes(file.status),
  );

  useIngestionStatus(sessionId, shouldPollIngestion);

  useEffect(() => {
    if (!sessionId || !readyForChat) {
      return;
    }

    setSessionFileStatus(sessionId, "ready");
  }, [sessionId, readyForChat, setSessionFileStatus]);

  const handleFilesSelected = (selectedFiles: File[]) => {
    if (!sessionId) {
      return;
    }

    mutate({ sessionId, files: selectedFiles });
  };

  return (
    <aside className="flex h-full max-h-full min-h-0 min-w-0 flex-col overflow-hidden rounded-xl border border-slate-800 bg-slate-900/40 p-4">
      <h2 className="mb-3 shrink-0 text-xs font-semibold uppercase tracking-wide text-slate-500">
        Documents
      </h2>

      {!sessionId ? (
        <p className="text-sm text-slate-500">
          Create a session before uploading documents.
        </p>
      ) : (
        <>
          <div className="shrink-0">
            <FileDropzone
              disabled={isPending}
              onFilesSelected={handleFilesSelected}
            />

            {isError ? (
              <div className="mt-2">
                <ErrorMessage message={getUploadError(error)} />
              </div>
            ) : null}
          </div>

          <div className="h-0 min-h-0 flex-1 overflow-y-auto">
            <UploadProgressList files={files} />
          </div>
        </>
      )}
    </aside>
  );
}
