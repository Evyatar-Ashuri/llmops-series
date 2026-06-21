import {
  getCreateSessionError,
  useCreateSession,
} from "../../hooks/useCreateSession";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Spinner } from "../ui/Spinner";

export function NewSessionButton() {
  const { mutate, isPending, isError, error } = useCreateSession();

  return (
    <div className="space-y-2">
      <button
        type="button"
        onClick={() => mutate()}
        disabled={isPending}
        className="flex w-full items-center justify-center gap-2 rounded-lg bg-sky-500 px-3 py-2 text-sm font-medium text-white transition hover:bg-sky-400 disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400"
      >
        {isPending ? <Spinner className="scale-75" /> : null}
        {isPending ? "Creating..." : "+ New Chat"}
      </button>
      {isError ? (
        <ErrorMessage message={getCreateSessionError(error)} />
      ) : null}
    </div>
  );
}
