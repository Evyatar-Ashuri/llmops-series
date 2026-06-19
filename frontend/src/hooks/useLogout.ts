import { useQueryClient } from "@tanstack/react-query";
import { getLogoutUrl } from "../api/client";
import { queryKeys } from "../lib/queryKeys";
import { useAuthStore } from "../stores/authStore";

export function useLogout() {
  const queryClient = useQueryClient();
  const clearAuth = useAuthStore((state) => state.clearAuth);

  return () => {
    clearAuth();
    queryClient.removeQueries({ queryKey: queryKeys.auth.me });
    window.location.href = getLogoutUrl();
  };
}
