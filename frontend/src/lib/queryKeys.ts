export const queryKeys = {
  auth: {
    me: ["auth", "me"] as const,
  },
  sessions: {
    all: ["sessions"] as const,
    detail: (id: string) => ["sessions", id] as const,
    messages: (id: string) => ["sessions", id, "messages"] as const,
  },
  health: ["health"] as const,
};
