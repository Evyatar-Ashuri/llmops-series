import { create } from "zustand";

const THEME_STORAGE_KEY = "llmops-theme";

export type ThemePreference = "light" | "dark" | "system";

interface UIState {
  isSidebarOpen: boolean;
  theme: ThemePreference;
  toggleSidebar: () => void;
  setTheme: (theme: ThemePreference) => void;
}

function readStoredTheme(): ThemePreference {
  const stored = localStorage.getItem(THEME_STORAGE_KEY);
  if (stored === "light" || stored === "dark" || stored === "system") {
    return stored;
  }

  return "system";
}

export const useUIStore = create<UIState>((set) => ({
  isSidebarOpen: true,
  theme: readStoredTheme(),

  toggleSidebar: () =>
    set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),

  setTheme: (theme) => {
    localStorage.setItem(THEME_STORAGE_KEY, theme);
    set({ theme });
  },
}));
