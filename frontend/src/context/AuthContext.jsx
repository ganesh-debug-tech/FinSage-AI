import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import { TOKEN_STORAGE_KEY } from "../services/api.js";
import { fetchCurrentUser, loginDemoUser } from "../services/auth.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const bootstrapTokenRef = useRef(localStorage.getItem(TOKEN_STORAGE_KEY));
  const [token, setToken] = useState(bootstrapTokenRef.current);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const persistSession = useCallback((data) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    setLoading(false);
  }, []);

  useEffect(() => {
    let active = true;

    async function bootstrap() {
      const existingToken = bootstrapTokenRef.current;
      bootstrapTokenRef.current = null;

      if (existingToken) {
        try {
          const profile = await fetchCurrentUser();
          if (active) {
            setUser(profile);
            setLoading(false);
          }
          return;
        } catch {
          if (!active) return;
          localStorage.removeItem(TOKEN_STORAGE_KEY);
          setToken(null);
        }
      }

      try {
        const data = await loginDemoUser();
        if (active) persistSession(data);
      } catch {
        if (active) setLoading(false);
      }
    }

    bootstrap();

    return () => {
      active = false;
    };
  }, [persistSession]);

  const value = useMemo(
    () => ({
      token,
      user,
      loading,
      isAuthenticated: Boolean(user && token),
    }),
    [token, user, loading]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
