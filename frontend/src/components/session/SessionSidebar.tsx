import { useState } from "react";
import { NavLink } from "react-router-dom";
import { useChatStore } from "../../stores/chatStore";
import { useSessionsList } from "../../hooks/useSessionsList";
import {
  getDeleteSessionError,
  useDeleteSession,
} from "../../hooks/useDeleteSession";
import { formatSessionSidebarLabel } from "../../lib/sessionUtils";
import { NewSessionButton } from "./NewSessionButton";
import { SessionDeleteDialog } from "./SessionDeleteDialog";

interface SessionSidebarProps {
  activeSessionId: string | null;
}

function formatSessionDate(value: string): string {
  return new Date(value).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });
}

export function SessionSidebar({ activeSessionId }: SessionSidebarProps) {
  const sessionIds = useChatStore((state) => state.sessionIds);
  const sessionsById = useChatStore((state) => state.sessionsById);
  const { isLoading, isError } = useSessionsList();
  const { mutate: deleteSession, isPending, error } = useDeleteSession();
  const [pendingDeleteSessionId, setPendingDeleteSessionId] = useState<
    string | null
  >(null);

  const pendingDeleteMeta = pendingDeleteSessionId
    ? sessionsById[pendingDeleteSessionId]
    : undefined;

  const pendingDeleteTitle = formatSessionSidebarLabel(
    pendingDeleteMeta?.title,
    pendingDeleteMeta?.documentCount ?? 0,
  );

  const handleConfirmDelete = () => {
    if (!pendingDeleteSessionId) {
      return;
    }

    deleteSession(pendingDeleteSessionId, {
      onSuccess: () => {
        setPendingDeleteSessionId(null);
      },
    });
  };

  return (
    <div className="h-full max-h-full min-h-0 min-w-0 overflow-hidden">
      <aside className="flex h-full max-h-full min-h-0 min-w-0 flex-col overflow-hidden rounded-xl border border-slate-800 bg-slate-900/40 p-4">
        <h2 className="mb-3 shrink-0 text-xs font-semibold uppercase tracking-wide text-slate-500">
          Sessions
        </h2>

        <div className="shrink-0">
          <NewSessionButton />
        </div>

        {isLoading ? (
          <p className="mt-4 text-xs text-slate-500">Loading sessions...</p>
        ) : null}

        {isError ? (
          <p className="mt-4 text-xs text-red-400">Could not load sessions.</p>
        ) : null}

        {sessionIds.length > 0 ? (
          <ul className="mt-4 h-0 min-h-0 flex-1 space-y-1 overflow-y-auto">
            {sessionIds.map((id) => {
              const meta = sessionsById[id];
              return (
                <li key={id} className="group relative">
                  <NavLink
                    to={`/chat/${id}`}
                    className={({ isActive }) =>
                      [
                        "block rounded-lg py-2 pl-3 pr-10 text-sm transition",
                        isActive || id === activeSessionId
                          ? "bg-sky-500/15 text-sky-300"
                          : "text-slate-400 hover:bg-slate-800 hover:text-slate-200",
                      ].join(" ")
                    }
                  >
                    <span className="block truncate">
                      {formatSessionSidebarLabel(
                        meta?.title,
                        meta?.documentCount ?? 0,
                      )}
                    </span>
                    {meta ? (
                      <span className="mt-1 block text-xs text-slate-500">
                        {formatSessionDate(meta.updatedAt)}
                      </span>
                    ) : null}
                  </NavLink>

                  <button
                    type="button"
                    aria-label={`Delete ${formatSessionSidebarLabel(meta?.title, meta?.documentCount ?? 0)}`}
                    onClick={(event) => {
                      event.preventDefault();
                      event.stopPropagation();
                      setPendingDeleteSessionId(id);
                    }}
                    className="absolute right-2 top-2 rounded-md p-1 text-slate-500 opacity-0 transition hover:bg-slate-800 hover:text-red-400 focus-visible:opacity-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-500 group-hover:opacity-100"
                  >
                    <span aria-hidden="true">🗑</span>
                  </button>
                </li>
              );
            })}
          </ul>
        ) : !isLoading ? (
          <p className="mt-4 text-xs text-slate-600">
            No sessions yet. Create one to start.
          </p>
        ) : null}
      </aside>

      {pendingDeleteSessionId ? (
        <SessionDeleteDialog
          sessionTitle={pendingDeleteTitle}
          isDeleting={isPending}
          errorMessage={error ? getDeleteSessionError(error) : undefined}
          onCancel={() => {
            if (!isPending) {
              setPendingDeleteSessionId(null);
            }
          }}
          onConfirm={handleConfirmDelete}
        />
      ) : null}
    </div>
  );
}
