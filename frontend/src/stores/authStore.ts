import { create } from "zustand";
import type { UserRead } from "../types/api";

interface AuthState {
  isAuthenticated: boolean;
  user: UserRead | null;
  setUser: (user: UserRead) => void;
  clearAuth: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  isAuthenticated: false,
  user: null,
  setUser: (user) =>
    set((state) => {
      if (state.isAuthenticated && state.user?.id === user.id) {
        return state;
      }

      return { isAuthenticated: true, user };
    }),
  clearAuth: () =>
    set((state) => {
      if (!state.isAuthenticated && state.user === null) {
        return state;
      }

      return { isAuthenticated: false, user: null };
    }),
}));
