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
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <AppHeader user={user} />
      <main className="mx-auto max-w-7xl px-4 py-4 sm:px-6">
        <Outlet context={{ user }} />
      </main>
    </div>
  );
}
