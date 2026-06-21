import { create } from "zustand";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  status?: "pending" | "sent" | "error";
}

interface ChatState {
  activeSessionId: string | null;
  sessionIds: string[];
  messagesBySession: Record<string, ChatMessage[]>;
  setActiveSessionId: (id: string | null) => void;
  registerSession: (id: string) => void;
  appendMessage: (
    sessionId: string,
    message: Omit<ChatMessage, "id" | "createdAt">,
  ) => void;
  markLastUserMessageSent: (sessionId: string) => void;
  markLastUserMessageError: (sessionId: string) => void;
  clearSession: (sessionId: string) => void;
}

function createMessage(
  message: Omit<ChatMessage, "id" | "createdAt">,
): ChatMessage {
  return {
    ...message,
    id: crypto.randomUUID(),
    createdAt: new Date().toISOString(),
  };
}

export const useChatStore = create<ChatState>((set) => ({
  activeSessionId: null,
  sessionIds: [],
  messagesBySession: {},

  setActiveSessionId: (id) =>
    set((state) => {
      if (state.activeSessionId === id) {
        return state;
      }

      return { activeSessionId: id };
    }),

  registerSession: (id) =>
    set((state) => {
      if (state.sessionIds.includes(id)) {
        return state;
      }

      return { sessionIds: [id, ...state.sessionIds] };
    }),

  appendMessage: (sessionId, message) =>
    set((state) => {
      const existing = state.messagesBySession[sessionId] ?? [];
      return {
        messagesBySession: {
          ...state.messagesBySession,
          [sessionId]: [...existing, createMessage(message)],
        },
      };
    }),

  markLastUserMessageSent: (sessionId) =>
    set((state) => {
      const messages = state.messagesBySession[sessionId];
      if (!messages?.length) {
        return state;
      }

      const updated = [...messages];
      for (let index = updated.length - 1; index >= 0; index -= 1) {
        if (updated[index]?.role === "user") {
          updated[index] = { ...updated[index], status: "sent" };
          break;
        }
      }

      return {
        messagesBySession: {
          ...state.messagesBySession,
          [sessionId]: updated,
        },
      };
    }),

  markLastUserMessageError: (sessionId) =>
    set((state) => {
      const messages = state.messagesBySession[sessionId];
      if (!messages?.length) {
        return state;
      }

      const updated = [...messages];
      for (let index = updated.length - 1; index >= 0; index -= 1) {
        if (updated[index]?.role === "user") {
          updated[index] = { ...updated[index], status: "error" };
          break;
        }
      }

      return {
        messagesBySession: {
          ...state.messagesBySession,
          [sessionId]: updated,
        },
      };
    }),

  clearSession: (sessionId) =>
    set((state) => {
      const { [sessionId]: _removed, ...messagesBySession } =
        state.messagesBySession;

      return {
        activeSessionId:
          state.activeSessionId === sessionId ? null : state.activeSessionId,
        sessionIds: state.sessionIds.filter((id) => id !== sessionId),
        messagesBySession,
      };
    }),
}));
