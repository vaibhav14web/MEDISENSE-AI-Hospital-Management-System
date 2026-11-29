"use client";

import React, { createContext, useContext, useEffect, useState, useCallback, useMemo } from "react";
import { UserSummary, LoginRequest, TokenResponse, ClinicalRole } from "@/types/auth";
import { api, setAccessToken, clearAccessToken } from "@/lib/api-client";

interface AuthContextType {
  user: UserSummary | null;
  role: ClinicalRole | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (credentials: LoginRequest) => Promise<TokenResponse>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<UserSummary | null>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserSummary | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // Hydrate auth session on mount:
  // First attempt to call /auth/me. If 401, the api client will automatically attempt
  // a silent refresh using the HttpOnly refresh_token cookie.
  const refreshProfile = useCallback(async (): Promise<UserSummary | null> => {
    try {
      const userProfile = await api.get<UserSummary>("/auth/me");
      setUser(userProfile);
      return userProfile;
    } catch {
      setUser(null);
      clearAccessToken();
      return null;
    }
  }, []);

  useEffect(() => {
    let mounted = true;
    const hydrate = async () => {
      try {
        await refreshProfile();
      } finally {
        if (mounted) {
          setIsLoading(false);
        }
      }
    };
    hydrate();
    return () => {
      mounted = false;
    };
  }, [refreshProfile]);

  const login = useCallback(async (credentials: LoginRequest): Promise<TokenResponse> => {
    setIsLoading(true);
    try {
      const response = await api.post<TokenResponse>("/auth/login", credentials, { skipAuth: true });
      setAccessToken(response.access_token);
      setUser(response.user);
      return response;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const logout = useCallback(async (): Promise<void> => {
    setIsLoading(true);
    try {
      await api.post("/auth/logout").catch(() => {
        // Logout failure should not block clearing local session
      });
    } finally {
      clearAccessToken();
      setUser(null);
      setIsLoading(false);
    }
  }, []);

  const value = useMemo<AuthContextType>(
    () => ({
      user,
      role: user?.role ?? null,
      isAuthenticated: !!user,
      isLoading,
      login,
      logout,
      refreshProfile,
    }),
    [user, isLoading, login, logout, refreshProfile]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
