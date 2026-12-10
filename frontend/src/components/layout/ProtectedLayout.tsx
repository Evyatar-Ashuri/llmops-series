import { Navigate, Outlet } from "react-router-dom";
import { useCurrentUser } from "../../hooks/useCurrentUser";
import { FullPageSpinner } from "../ui/Spinner";
import { AppHeader } from "./AppHeader";

export function ProtectedLayout() {
  const { data: user, isLoading, isError } = useCurrentUser();

  if (isLoading) {
    return <FullPageSpinner label="Checking authentication..." />;
  }

  if (isError || !user) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="flex h-full max-h-full min-h-0 flex-col overflow-hidden bg-slate-950 text-slate-100">
      <AppHeader user={user} />
      <main className="mx-auto flex h-0 min-h-0 w-full max-w-7xl flex-1 flex-col overflow-hidden px-4 py-4 sm:px-6">
        <Outlet context={{ user }} />
      </main>
    </div>
  );
}
