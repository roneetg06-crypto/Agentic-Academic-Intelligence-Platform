import { createContext, useContext, useEffect, useState } from 'react';
import api, { setAccessToken, setLogoutHandler } from '../lib/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const logout = () => {
    setAccessToken(null);
    localStorage.removeItem('rrr_refresh_token');
    setUser(null);
  };

  useEffect(() => {
    setLogoutHandler(logout);
    const refreshToken = localStorage.getItem('rrr_refresh_token');
    if (!refreshToken) {
      setLoading(false);
      return;
    }

    api
      .post('/auth/refresh', { refresh_token: refreshToken })
      .then(({ data }) => {
        setAccessToken(data.access_token);
        localStorage.setItem('rrr_refresh_token', data.refresh_token);
        return api.get('/auth/me');
      })
      .then(({ data }) => setUser(data))
      .catch(() => logout())
      .finally(() => setLoading(false));
  }, []);

  const login = async (email, password) => {
    const { data } = await api.post('/auth/login', { email, password });
    setAccessToken(data.access_token);
    localStorage.setItem('rrr_refresh_token', data.refresh_token);
    const me = await api.get('/auth/me');
    setUser(me.data);
    return me.data;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        role: user?.role || null,
        login,
        logout,
        loading,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
