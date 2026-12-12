import { createContext, useContext, useEffect, useState } from "react";
import { getStoredUser, clearSession } from "../../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(getStoredUser);

  useEffect(() => {
    setUser(getStoredUser());
  }, []);

  const value = {
    user,
    login: (nextUser) => setUser(nextUser),
    logout: () => {
      clearSession();
      setUser(null);
    },
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
