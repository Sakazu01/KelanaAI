"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { authFetch, clearToken, setToken } from "@/lib/auth";
import type { User } from "@/lib/types";

type Status = "loading" | "ready";

type AuthContextValue = {
  user: User | null;
  status: Status;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  /** Asks first; false when the traveller changes their mind. */
  logout: () => boolean;
  setTravellerType: (type: NonNullable<User["traveller_type"]>) => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

const IDLE_LIMIT_MS = 15 * 60 * 1000;
const ACTIVITY_EVENTS = ["mousemove", "keydown", "click", "scroll", "touchstart"];

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}

async function fetchMe(): Promise<User | null> {
  const response = await authFetch("/api/v1/auth/me");
  if (!response.ok) return null;
  return response.json();
}

export default function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<Status>("loading");

  useEffect(() => {
    fetchMe()
      .then((me) => {
        if (!me) clearToken();
        setUser(me);
      })
      .finally(() => setStatus("ready"));
  }, []);

  async function login(email: string, password: string) {
    const response = await authFetch("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    if (!response.ok) throw new Error("Invalid email or password");
    const { access_token } = await response.json();
    setToken(access_token);
    setUser(await fetchMe());
  }

  async function register(name: string, email: string, password: string) {
    const response = await authFetch("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    });
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      throw new Error(body?.detail ?? "Couldn't create your account");
    }
    await login(email, password);
  }

  function signOut() {
    clearToken();
    setUser(null);
  }

  function logout() {
    if (!window.confirm("Are you sure you want to log out?")) return false;
    signOut();
    return true;
  }

  async function setTravellerType(type: NonNullable<User["traveller_type"]>) {
    const response = await authFetch("/api/v1/auth/me", {
      method: "PATCH",
      body: JSON.stringify({ traveller_type: type }),
    });
    if (!response.ok) throw new Error("Couldn't save traveller type");
    setUser((current) => current && { ...current, traveller_type: type });
  }

  // Log out after IDLE_LIMIT_MS with no user activity.
  useEffect(() => {
    if (!user) return;
    let timer: ReturnType<typeof setTimeout>;
    const reset = () => {
      clearTimeout(timer);
      timer = setTimeout(signOut, IDLE_LIMIT_MS);
    };
    reset();
    ACTIVITY_EVENTS.forEach((e) => window.addEventListener(e, reset, { passive: true }));
    return () => {
      clearTimeout(timer);
      ACTIVITY_EVENTS.forEach((e) => window.removeEventListener(e, reset));
    };
  }, [user]);

  return (
    <AuthContext.Provider value={{ user, status, login, register, logout, setTravellerType }}>
      {children}
    </AuthContext.Provider>
  );
}
