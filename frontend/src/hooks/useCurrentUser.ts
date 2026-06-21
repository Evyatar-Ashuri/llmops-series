import { useEffect, useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import { getCurrentUser } from "../api/auth.api";
import { ApiError } from "../api/client";
import { queryKeys } from "../lib/queryKeys";
import { useAuthStore } from "../stores/authStore";

const AUTH_STALE_TIME_MS = 5 * 60 * 1000;

export function useCurrentUser() {
  const syncedUserIdRef = useRef<string | null>(null);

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
    if (!query.data) {
      return;
    }

    if (syncedUserIdRef.current === query.data.id) {
      return;
    }

    syncedUserIdRef.current = query.data.id;
    useAuthStore.getState().setUser(query.data);
  }, [query.data]);

  useEffect(() => {
    if (!query.isError) {
      return;
    }

    const error = query.error;
    if (error instanceof ApiError && error.status === 401) {
      syncedUserIdRef.current = null;
      useAuthStore.getState().clearAuth();
    }
  }, [query.isError, query.error]);

  return query;
}
