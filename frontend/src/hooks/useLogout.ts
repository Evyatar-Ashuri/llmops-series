import { useQueryClient } from "@tanstack/react-query";
import { getLogoutUrl } from "../api/client";
import { queryKeys } from "../lib/queryKeys";
import { useAuthStore } from "../stores/authStore";
import { useChatStore } from "../stores/chatStore";
import { useUploadStore } from "../stores/uploadStore";

export function useLogout() {
  const queryClient = useQueryClient();
  const clearAuth = useAuthStore((state) => state.clearAuth);
  const resetChat = useChatStore((state) => state.reset);
  const resetUpload = useUploadStore((state) => state.reset);

  return () => {
    clearAuth();
    resetChat();
    resetUpload();
    queryClient.removeQueries({ queryKey: queryKeys.auth.me });
    queryClient.removeQueries({ queryKey: queryKeys.sessions.all });
    window.location.href = getLogoutUrl();
  };
}
