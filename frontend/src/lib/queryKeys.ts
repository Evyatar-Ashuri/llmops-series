export const queryKeys = {
  auth: {
    me: ["auth", "me"] as const,
  },
  sessions: {
    all: ["sessions"] as const,
    detail: (id: string) => ["sessions", id] as const,
    messages: (id: string) => ["sessions", id, "messages"] as const,
    documents: (id: string) => ["sessions", id, "documents"] as const,
    ingestionStatus: (id: string) =>
      ["sessions", id, "ingestion-status"] as const,
  },
  health: ["health"] as const,
};
