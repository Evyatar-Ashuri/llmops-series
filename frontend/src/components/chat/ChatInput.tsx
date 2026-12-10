import { useState, type FormEvent, type KeyboardEvent } from "react";
import {
  getSendMessageError,
  useSendMessage,
} from "../../hooks/useSendMessage";
import { ErrorMessage } from "../ui/ErrorMessage";

interface ChatInputProps {
  sessionId: string;
  disabled?: boolean;
}

export function ChatInput({ sessionId, disabled = false }: ChatInputProps) {
  const [message, setMessage] = useState("");
  const { mutate, isPending, isError, error } = useSendMessage(sessionId);

  const submit = () => {
    const trimmed = message.trim();
    if (!trimmed || isPending || disabled) {
      return;
    }

    mutate(
      { session_id: sessionId, message: trimmed },
      {
        onSuccess: () => setMessage(""),
      },
    );
  };

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    submit();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      submit();
    }
  };

  return (
    <form onSubmit={handleSubmit} className="shrink-0 border-t border-slate-800 pt-4">
      <div className="flex gap-2">
        <textarea
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled || isPending}
          rows={2}
          placeholder="Ask a question about your documents..."
          aria-label="Chat message"
          className="flex-1 resize-none rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500 disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={disabled || isPending || !message.trim()}
          className="self-end rounded-lg bg-sky-500 px-4 py-2 text-sm font-medium text-white transition hover:bg-sky-400 disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400"
        >
          {isPending ? "..." : "Send"}
        </button>
      </div>
      {isError ? (
        <div className="mt-2">
          <ErrorMessage message={getSendMessageError(error)} />
        </div>
      ) : null}
    </form>
  );
}
