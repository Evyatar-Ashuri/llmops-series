import type { UploadFile } from "../../stores/uploadStore";
import { formatFileSize } from "../../lib/fileUtils";

interface UploadProgressListProps {
  files: UploadFile[];
}

const statusLabels: Record<UploadFile["status"], string> = {
  queued: "Queued",
  uploading: "Uploading...",
  processing: "Processing...",
  done: "Done",
  error: "Failed",
};

const statusColors: Record<UploadFile["status"], string> = {
  queued: "text-slate-500",
  uploading: "text-sky-400",
  processing: "text-amber-400",
  done: "text-emerald-400",
  error: "text-red-400",
};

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
            <p className="truncate text-sm text-slate-200" title={file.name}>
              {file.name}
            </p>
            <span className="shrink-0 text-xs text-slate-500">
              {formatFileSize(file.size)}
            </span>
          </div>
          <p className={`mt-1 text-xs ${statusColors[file.status]}`}>
            {statusLabels[file.status]}
          </p>
          {file.error ? (
            <p className="mt-1 text-xs text-red-400">{file.error}</p>
          ) : null}
        </li>
      ))}
    </ul>
  );
}
