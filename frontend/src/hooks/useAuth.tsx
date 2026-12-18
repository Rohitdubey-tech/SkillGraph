import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, TOKEN_KEY } from "@/lib/api";

export interface User { id: number; name: string; email: string }
export interface Profile {
  user: User; headline: string | null; location: string | null; experience_years: number | null;
  target_role: string | null; skills: string[];
}

interface AuthCtx {
  user: User | null;
  profile: Profile | null;
  ready: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  demo: () => Promise<void>;
  logout: () => void;
  saveProfile: (p: Partial<Omit<Profile, "user">>) => Promise<void>;
}

const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [ready, setReady] = useState(false);

  const loadProfile = useCallback(async () => {
    try {
      const p = await api<Profile>("/api/profile");
      setProfile(p);
      setUser(p.user);
    } catch {
      localStorage.removeItem(TOKEN_KEY);
      setUser(null);
      setProfile(null);
    }
  }, []);

  useEffect(() => {
    (async () => {
      if (localStorage.getItem(TOKEN_KEY)) await loadProfile();
      setReady(true);
    })();
  }, [loadProfile]);

  const accept = async (r: { token: string; user: User }) => {
    localStorage.setItem(TOKEN_KEY, r.token);
    setUser(r.user);
    await loadProfile();
  };

  const value: AuthCtx = {
    user, profile, ready,
    login: async (email, password) => accept(await api("/api/auth/login", { method: "POST", json: { email, password } })),
    register: async (name, email, password) =>
      accept(await api("/api/auth/register", { method: "POST", json: { name, email, password } })),
    demo: async () => accept(await api("/api/auth/demo", { method: "POST" })),
    logout: () => {
      localStorage.removeItem(TOKEN_KEY);
      setUser(null);
      setProfile(null);
    },
    saveProfile: async (p) => {
      const r = await api<Profile>("/api/profile", { method: "PUT", json: p });
      setProfile(r);
    },
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth outside provider");
  return c;
}
