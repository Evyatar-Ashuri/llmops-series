import type { UploadFile, UploadFileStatus } from "../../stores/uploadStore";
import { formatFileSize } from "../../lib/fileUtils";

interface UploadProgressListProps {
  files: UploadFile[];
}

const statusLabels: Record<UploadFileStatus, string> = {
  queued: "Queued",
  uploading: "Uploading...",
  uploaded: "Uploaded",
  processing: "Processing...",
  ready: "Processed",
  error: "Failed",
};

const statusColors: Record<UploadFileStatus, string> = {
  queued: "text-slate-500",
  uploading: "text-sky-400",
  uploaded: "text-sky-300",
  processing: "text-amber-400",
  ready: "text-emerald-400",
  error: "text-red-400",
};

function renderStatusLabel(status: UploadFileStatus): string {
  if (status === "ready") {
    return "Processed";
  }

  if (status === "error") {
    return "Failed";
  }

  return statusLabels[status];
}

export function UploadProgressList({ files }: UploadProgressListProps) {
  if (files.length === 0) {
    return null;
  }

  return (
    <ul className="mt-4 space-y-2">
      {files.map((file) => (
        <li
          key={file.id}
          className="rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2"
        >
          <div className="flex items-start justify-between gap-2">
            <p className="truncate text-sm text-slate-200">{file.name}</p>
            {file.size > 0 ? (
              <span className="shrink-0 text-xs text-slate-500">
                {formatFileSize(file.size)}
              </span>
            ) : null}
          </div>
          <p
            className={`mt-1 text-xs ${statusColors[file.status]}`}
            aria-live="polite"
          >
            {file.status === "ready" ? "✅ " : null}
            {file.status === "error" ? "❌ " : null}
            {renderStatusLabel(file.status)}
          </p>
          {file.error ? (
            <p className="mt-1 text-xs text-red-400">{file.error}</p>
          ) : null}
        </li>
      ))}
    </ul>
  );
}
