"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import {
  type AuthUser,
  clearMemoryToken,
  fetchCurrentUser,
  getMemoryToken,
  loginWithCredentials,
  logoutSession,
  refreshAccessToken,
} from "@/lib/auth-client";

export type SessionStatus = "loading" | "authenticated" | "unauthenticated";

interface AuthContextValue {
  status: SessionStatus;
  user: AuthUser | null;
  login: (input: { tenantSlug: string; email: string; password: string }) => Promise<AuthUser>;
  logout: () => Promise<void>;
  refreshSession: () => Promise<boolean>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({
  children,
  skipInitialRefresh = false,
}: {
  children: ReactNode;
  skipInitialRefresh?: boolean;
}) {
  const [status, setStatus] = useState<SessionStatus>(
    skipInitialRefresh ? "unauthenticated" : "loading",
  );
  const [user, setUser] = useState<AuthUser | null>(null);

  const restoreSession = useCallback(async () => {
    try {
      if (!getMemoryToken()) {
        const refreshed = await refreshAccessToken();
        if (!refreshed) {
          setUser(null);
          setStatus("unauthenticated");
          return false;
        }
      }
      const me = await fetchCurrentUser();
      setUser(me);
      setStatus("authenticated");
      return true;
    } catch {
      clearMemoryToken();
      setUser(null);
      setStatus("unauthenticated");
      return false;
    }
  }, []);

  useEffect(() => {
    if (skipInitialRefresh) return;
    let active = true;
    (async () => {
      if (!active) return;
      await restoreSession();
    })();
    return () => {
      active = false;
    };
  }, [skipInitialRefresh, restoreSession]);

  const login = useCallback(
    async (input: { tenantSlug: string; email: string; password: string }) => {
      const me = await loginWithCredentials(input);
      setUser(me);
      setStatus("authenticated");
      return me;
    },
    [],
  );

  const logout = useCallback(async () => {
    await logoutSession();
    setUser(null);
    setStatus("unauthenticated");
  }, []);

  return (
    <AuthContext.Provider
      value={{
        status,
        user,
        login,
        logout,
        refreshSession: restoreSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider.");
  }
  return ctx;
}
