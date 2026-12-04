interface SessionDeleteDialogProps {
  sessionTitle: string;
  isDeleting: boolean;
  errorMessage?: string;
  onCancel: () => void;
  onConfirm: () => void;
}

export function SessionDeleteDialog({
  sessionTitle,
  isDeleting,
  errorMessage,
  onCancel,
  onConfirm,
}: SessionDeleteDialogProps) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 px-4"
      role="presentation"
      onClick={onCancel}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="delete-session-title"
        className="w-full max-w-md rounded-xl border border-slate-800 bg-slate-900 p-6 shadow-xl"
        onClick={(event) => event.stopPropagation()}
      >
        <h3
          id="delete-session-title"
          className="text-lg font-semibold text-slate-100"
        >
          Delete session?
        </h3>

        <p className="mt-2 text-sm text-slate-400">
          This will permanently delete{" "}
          <span className="text-slate-200">{sessionTitle}</span>, including:
        </p>

        <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-slate-400">
          <li>Chat history</li>
          <li>Uploaded documents</li>
          <li>Vector embeddings</li>
        </ul>

        <p className="mt-3 text-xs text-red-400/90">
          This action cannot be undone.
        </p>

        {errorMessage ? (
          <p className="mt-3 text-sm text-red-400">{errorMessage}</p>
        ) : null}

        <div className="mt-6 flex justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            disabled={isDeleting}
            className="rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-300 transition hover:bg-slate-800 disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={isDeleting}
            className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-red-500 disabled:opacity-50"
          >
            {isDeleting ? "Deleting..." : "Delete"}
          </button>
        </div>
      </div>
    </div>
  );
}
