import { useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, keepToken, refreshSession, type Session } from "./api";
import type { Company } from "./types";

interface Auth {
  session: Session | null;
  loading: boolean;
  logIn: (path: "login" | "register" | "demo", data?: unknown) => Promise<void>;
  logOut: () => Promise<void>;
  setCompany: (company: Company) => void;
}

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const queries = useQueryClient();

  // When the page opens, check whether the person is still logged in.
  useEffect(() => {
    refreshSession().then((found) => { setSession(found); setLoading(false); });
  }, []);

  const value: Auth = {
    session,
    loading,
    logIn: async (path, data = {}) => {
      const next = await api<Session>(`auth/${path}/`, "POST", data);
      queries.clear(); // Never show the last person's data to the next one.
      setSession(keepToken(next));
    },
    logOut: async () => {
      await api("auth/logout/", "POST").catch(() => {});
      window.location.href = "/"; // A full reload also clears the token from memory.
    },
    setCompany: (company) => setSession((now) => now && { ...now, company }),
  };
  return <AuthContext value={value}>{children}</AuthContext>;
}

export function useAuth() {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error("useAuth must be used inside AuthProvider");
  return auth;
}

/** For pages behind the login, where a session always exists. */
export function useSession() {
  return useAuth().session!;
}
