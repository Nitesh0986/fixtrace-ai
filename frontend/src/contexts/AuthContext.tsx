import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "../services/api";
import type { User } from "../types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: {
    email: string;
    full_name: string;
    password: string;
    role?: string;
  }) => Promise<User>;
  logout: () => void;
  canEdit: boolean;
  isAdmin: boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("fixtrace_token"));
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem("fixtrace_user");
    try {
      return raw ? (JSON.parse(raw) as User) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState<boolean>(!!token);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get<User>("/api/auth/me")
      .then((res) => {
        setUser(res.data);
        localStorage.setItem("fixtrace_user", JSON.stringify(res.data));
      })
      .catch(() => {
        localStorage.removeItem("fixtrace_token");
        localStorage.removeItem("fixtrace_user");
        setToken(null);
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, [token]);

  const login = async (email: string, password: string): Promise<User> => {
    const res = await api.post<{ access_token: string; user: User }>("/api/auth/login", {
      email,
      password,
    });
    localStorage.setItem("fixtrace_token", res.data.access_token);
    localStorage.setItem("fixtrace_user", JSON.stringify(res.data.user));
    setToken(res.data.access_token);
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload: {
    email: string;
    full_name: string;
    password: string;
    role?: string;
  }): Promise<User> => {
    const res = await api.post<{ access_token: string; user: User }>("/api/auth/register", payload);
    localStorage.setItem("fixtrace_token", res.data.access_token);
    localStorage.setItem("fixtrace_user", JSON.stringify(res.data.user));
    setToken(res.data.access_token);
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = () => {
    localStorage.removeItem("fixtrace_token");
    localStorage.removeItem("fixtrace_user");
    setToken(null);
    setUser(null);
  };

  const canEdit = !!user && ["admin", "authority", "inspector", "maintenance"].includes(user.role);
  const isAdmin = !!user && user.role === "admin";

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, canEdit, isAdmin }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
