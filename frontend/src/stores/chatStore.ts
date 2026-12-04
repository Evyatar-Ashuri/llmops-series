import { create } from "zustand";
import type { SessionSummary } from "../types/api";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  status?: "pending" | "sent" | "error";
}

export interface SessionMeta {
  id: string;
  title: string | null;
  createdAt: string;
  updatedAt: string;
  ingestionStatus: string;
  readyForChat: boolean;
  documentCount: number;
}

interface ChatState {
  activeSessionId: string | null;
  sessionIds: string[];
  sessionsById: Record<string, SessionMeta>;
  messagesBySession: Record<string, ChatMessage[]>;
  setActiveSessionId: (id: string | null) => void;
  registerSession: (id: string) => void;
  upsertSession: (session: SessionSummary) => void;
  hydrateSessions: (sessions: SessionSummary[]) => void;
  setMessagesForSession: (
    sessionId: string,
    messages: Array<{
      id: string;
      role: "user" | "assistant";
      content: string;
      created_at: string;
    }>,
  ) => void;
  appendMessage: (
    sessionId: string,
    message: Omit<ChatMessage, "id" | "createdAt">,
  ) => void;
  markLastUserMessageSent: (sessionId: string) => void;
  markLastUserMessageError: (sessionId: string) => void;
  clearSession: (sessionId: string) => void;
  reset: () => void;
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

const initialState = {
  activeSessionId: null,
  sessionIds: [] as string[],
  sessionsById: {} as Record<string, SessionMeta>,
  messagesBySession: {} as Record<string, ChatMessage[]>,
};

export const useChatStore = create<ChatState>((set) => ({
  ...initialState,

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

  upsertSession: (session) =>
    set((state) => {
      const meta: SessionMeta = {
        id: session.id,
        title: session.title,
        createdAt: session.created_at,
        updatedAt: session.updated_at,
        ingestionStatus: session.ingestion_status,
        readyForChat: session.ready_for_chat,
        documentCount: session.document_count,
      };

      return {
        sessionIds: state.sessionIds.includes(session.id)
          ? state.sessionIds
          : [session.id, ...state.sessionIds],
        sessionsById: {
          ...state.sessionsById,
          [session.id]: meta,
        },
      };
    }),

  hydrateSessions: (sessions) =>
    set(() => {
      const sessionsById: Record<string, SessionMeta> = {};
      const sessionIds = sessions.map((session) => {
        sessionsById[session.id] = {
          id: session.id,
          title: session.title,
          createdAt: session.created_at,
          updatedAt: session.updated_at,
          ingestionStatus: session.ingestion_status,
          readyForChat: session.ready_for_chat,
          documentCount: session.document_count,
        };
        return session.id;
      });

      return { sessionIds, sessionsById };
    }),

  setMessagesForSession: (sessionId, messages) =>
    set((state) => ({
      messagesBySession: {
        ...state.messagesBySession,
        [sessionId]: messages.map((message) => ({
          id: message.id,
          role: message.role,
          content: message.content,
          createdAt: message.created_at,
          status: "sent",
        })),
      },
    })),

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
      const { [sessionId]: _meta, ...sessionsById } = state.sessionsById;

      return {
        activeSessionId:
          state.activeSessionId === sessionId ? null : state.activeSessionId,
        sessionIds: state.sessionIds.filter((id) => id !== sessionId),
        sessionsById,
        messagesBySession,
      };
    }),

  reset: () => set(initialState),
}));
