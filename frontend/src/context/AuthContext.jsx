import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { apiFetch as serviceApiFetch, clearToken, getToken, setToken } from "../services/api";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:5000";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState(null);

  const apiFetch = useCallback(async (path, options = {}) => {
    return serviceApiFetch(path, options);
  }, []);

  const checkSession = useCallback(async () => {
    const token = getToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }

    try {
      const res = await apiFetch("/me");
      const data = await res.json();
      if (res.ok && data.success) {
        setUser((prev) => ({
          ...data.user,
          cart_count: data.user.cart_count ?? prev?.cart_count ?? 0,
        }));
      } else {
        clearToken();
        setUser(null);
      }
    } catch (error) {
      console.error("checkSession failed", error);
      clearToken();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [apiFetch, getToken]);

  useEffect(() => {
    checkSession();
  }, [checkSession]);

  const login = async (username, password) => {
    const res = await fetch(`${API_BASE}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const data = await res.json();

    if (!res.ok || !data.success) {
      throw new Error(data.message || "Login failed");
    }

    setToken(data.token);
    await checkSession();
    return data;
  };

  const register = async ({ username, email, full_name, password }) => {
    const res = await fetch(`${API_BASE}/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, email, full_name, password }),
    });
    const data = await res.json();

    if (!res.ok || !data.success) {
      throw new Error(data.message || "Registration failed");
    }

    return data;
  };

  const logout = async () => {
    clearToken();
    setUser(null);
  };

  const updateCartCount = (count) => {
    setUser((prev) => (prev ? { ...prev, cart_count: count } : prev));
  };

  const value = useMemo(
    () => ({
      API_BASE,
      loading,
      user,
      isAuthenticated: Boolean(user),
      token: getToken(),
      apiFetch,
      checkSession,
      login,
      register,
      logout,
      updateCartCount,
      setUser,
    }),
    [loading, user, apiFetch, checkSession, getToken]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
