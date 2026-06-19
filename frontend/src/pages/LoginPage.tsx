import { Navigate } from "react-router-dom";
import { GoogleLoginButton } from "../components/auth/GoogleLoginButton";
import { FullPageSpinner } from "../components/ui/Spinner";
import { useCurrentUser } from "../hooks/useCurrentUser";

export function LoginPage() {
  const { data: user, isLoading, isError } = useCurrentUser();

  if (isLoading) {
    return <FullPageSpinner label="Checking authentication..." />;
  }

  if (user) {
    return <Navigate to="/chat" replace />;
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-12">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/60 p-8 shadow-xl shadow-black/20">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-sky-500/15 text-lg font-semibold text-sky-300">
            R
          </div>
          <h1 className="text-2xl font-semibold text-slate-100">
            Sign in to LLMOps Series
          </h1>
          <p className="mt-2 text-sm text-slate-400">
            Upload documents and chat with your knowledge base.
          </p>
        </div>

        <GoogleLoginButton />

        {isError ? (
          <p className="mt-4 text-center text-sm text-slate-500">
            Sign in to continue to your workspace.
          </p>
        ) : null}

        <p className="mt-8 text-center text-xs text-slate-600">
          After Google sign-in, you will be redirected back to the app.
          {" "}
          Backend OAuth callback must point to this SPA — see{" "}
          <code className="text-slate-500">VITE_APP_URL</code> in{" "}
          <code className="text-slate-500">.env.example</code>.
        </p>
      </div>
    </div>
  );
}
