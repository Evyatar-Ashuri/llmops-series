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
  setUser: (user) => set({ isAuthenticated: true, user }),
  clearAuth: () => set({ isAuthenticated: false, user: null }),
}));
