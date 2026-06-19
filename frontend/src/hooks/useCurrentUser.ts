import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { getCurrentUser } from "../api/auth.api";
import { ApiError } from "../api/client";
import { queryKeys } from "../lib/queryKeys";
import { useAuthStore } from "../stores/authStore";

const AUTH_STALE_TIME_MS = 5 * 60 * 1000;

export function useCurrentUser() {
  const setUser = useAuthStore((state) => state.setUser);
  const clearAuth = useAuthStore((state) => state.clearAuth);

  const query = useQuery({
    queryKey: queryKeys.auth.me,
    queryFn: getCurrentUser,
    staleTime: AUTH_STALE_TIME_MS,
    retry: (failureCount, error) => {
      if (error instanceof ApiError && error.status === 401) {
        return false;
      }

      return failureCount < 1;
    },
  });

  useEffect(() => {
    if (query.data) {
      setUser(query.data);
    }
  }, [query.data, setUser]);

  useEffect(() => {
    if (!query.isError) {
      return;
    }

    const error = query.error;
    if (error instanceof ApiError && error.status === 401) {
      clearAuth();
    }
  }, [query.isError, query.error, clearAuth]);

  return query;
}
