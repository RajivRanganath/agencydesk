import { createContext, useContext, useEffect, useState } from 'react';
import api, { clearSession } from '../services/api';

const AuthContext = createContext();

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [memberships, setMemberships] = useState([]);
  const [agency, setAgency] = useState(null);
  const [demoAccounts, setDemoAccounts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Empty unless the server runs in demo mode
    api.get('/demo').then((res) => setDemoAccounts(res.data.accounts)).catch(() => {});

    const restore = async () => {
      if (localStorage.getItem('access_token')) {
        try {
          const res = await api.get('/auth/me');
          const stored = JSON.parse(localStorage.getItem('memberships') || '[]');
          setMemberships(stored);
          setAgency(stored.find((m) => m.agency_id === localStorage.getItem('agency_id')) || stored[0] || null);
          setUser(res.data);
        } catch {
          clearSession();
        }
      }
      setLoading(false);
    };
    restore();
  }, []);

  const chooseAgency = (membership) => {
    if (membership) localStorage.setItem('agency_id', membership.agency_id);
    setAgency(membership || null);
  };

  const login = async (email, password) => {
    const form = new FormData();
    form.append('username', email);
    form.append('password', password);
    const { data } = await api.post('/auth/login', form);
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('memberships', JSON.stringify(data.memberships));
    setMemberships(data.memberships);
    chooseAgency(data.memberships[0]);
    setUser(data.user);
  };

  const logout = () => {
    clearSession();
    window.location.assign('/login');
  };

  const value = {
    user,
    memberships,
    agency,
    isClient: agency?.role === 'client_user',
    isDemo: demoAccounts.length > 0,
    demoAccounts,
    login,
    logout,
    switchAgency: (id) => chooseAgency(memberships.find((m) => m.agency_id === id)),
    loading,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
