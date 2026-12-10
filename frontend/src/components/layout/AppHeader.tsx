import type { UserRead } from "../../types/api";
import { Avatar } from "../ui/Avatar";
import { useLogout } from "../../hooks/useLogout";

interface AppHeaderProps {
  user: UserRead;
}

export function AppHeader({ user }: AppHeaderProps) {
  const logout = useLogout();
  const displayName = user.full_name ?? user.email;

  return (
    <header className="shrink-0 border-b border-slate-800 bg-slate-950/80 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-3">
          <div
            aria-hidden="true"
            className="flex h-9 w-9 items-center justify-center rounded-lg bg-sky-500/15 text-sm font-semibold text-sky-300"
          >
            R
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-100">LLMOps Series</p>
            <p className="text-xs text-slate-500">Document chat workspace</p>
          </div>
        </div>

        <div className="flex items-center gap-3 sm:gap-4">
          <div className="hidden items-center gap-3 sm:flex">
            <Avatar
              name={user.full_name}
              email={user.email}
              pictureUrl={user.picture_url}
              size="sm"
            />
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-slate-200">
                {displayName}
              </p>
              {user.full_name ? (
                <p className="truncate text-xs text-slate-500">{user.email}</p>
              ) : null}
            </div>
          </div>

          <button
            type="button"
            onClick={logout}
            className="rounded-lg border border-slate-700 px-3 py-2 text-sm font-medium text-slate-200 transition hover:border-slate-600 hover:bg-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400"
          >
            Logout
          </button>
        </div>
      </div>
    </header>
  );
}
