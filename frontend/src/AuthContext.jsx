import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api } from "./api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("arth_user") || "null");
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem("arth_access"));

  useEffect(() => {
    const expire = () => {
      setToken(null);
      setUser(null);
    };
    window.addEventListener("arth:session-expired", expire);
    return () => window.removeEventListener("arth:session-expired", expire);
  }, []);

  const value = useMemo(
    () => ({
      user,
      isAuthenticated: Boolean(token && user),
      async login(email, password) {
        const { data } = await api.post("/auth/login", { email, password });
        localStorage.setItem("arth_access", data.access);
        localStorage.setItem("arth_refresh", data.refresh);
        localStorage.setItem("arth_user", JSON.stringify(data.user));
        setToken(data.access);
        setUser(data.user);
      },
      async register(name, email, password) {
        await api.post("/auth/register", { name, email, password });
      },
      async logout() {
        const refresh = localStorage.getItem("arth_refresh");
        try {
          if (refresh) await api.post("/auth/logout", { refresh });
        } finally {
          localStorage.removeItem("arth_access");
          localStorage.removeItem("arth_refresh");
          localStorage.removeItem("arth_user");
          setToken(null);
          setUser(null);
        }
      },
    }),
    [token, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
