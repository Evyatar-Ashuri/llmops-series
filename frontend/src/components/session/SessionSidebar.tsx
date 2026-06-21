import { NavLink } from "react-router-dom";
import { useChatStore } from "../../stores/chatStore";
import { truncateSessionId } from "../../lib/fileUtils";
import { NewSessionButton } from "./NewSessionButton";

interface SessionSidebarProps {
  activeSessionId: string | null;
}

export function SessionSidebar({ activeSessionId }: SessionSidebarProps) {
  const sessionIds = useChatStore((state) => state.sessionIds);

  return (
    <aside className="flex h-full flex-col rounded-xl border border-slate-800 bg-slate-900/40 p-4">
      <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-500">
        Sessions
      </h2>

      <NewSessionButton />

      {sessionIds.length > 0 ? (
        <ul className="mt-4 flex-1 space-y-1 overflow-y-auto">
          {sessionIds.map((id) => (
            <li key={id}>
              <NavLink
                to={`/chat/${id}`}
                className={({ isActive }) =>
                  [
                    "block rounded-lg px-3 py-2 text-sm transition",
                    isActive || id === activeSessionId
                      ? "bg-sky-500/15 text-sky-300"
                      : "text-slate-400 hover:bg-slate-800 hover:text-slate-200",
                  ].join(" ")
                }
                title={id}
              >
                Chat {truncateSessionId(id)}
              </NavLink>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-4 text-xs text-slate-600">
          No sessions yet. Create one to start.
        </p>
      )}
    </aside>
  );
}
