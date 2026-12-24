import { createContext, useContext, useEffect, useState } from 'react';
import api, { clearSession } from '../services/api';
import { today } from '../services/format';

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
    const demo = api.get('/demo').then((res) => setDemoAccounts(res.data.accounts)).catch(() => {});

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
    };
    Promise.all([demo, restore()]).then(() => setLoading(false));
  }, []);

  const chooseAgency = (membership) => {
    if (membership) localStorage.setItem('agency_id', membership.agency_id);
    setAgency(membership || null);
  };

  const enter = (data) => {
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('memberships', JSON.stringify(data.memberships));
    setMemberships(data.memberships);
    chooseAgency(data.memberships[0]);
    setUser(data.user);
  };

  const login = async (email, password) => {
    const form = new FormData();
    form.append('username', email);
    form.append('password', password);
    enter((await api.post('/auth/login', form)).data);
  };

  /** Every visitor has their own copy of the sample data. All demo roles share that copy. */
  const demoLogin = async (account) => {
    const { data } = await api.post('/demo/login', { account, sandbox: localStorage.getItem('demo_sandbox'), today: today() });
    localStorage.setItem('demo_sandbox', data.sandbox);
    enter(data);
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
    demoLogin,
    logout,
    switchAgency: (id) => chooseAgency(memberships.find((m) => m.agency_id === id)),
    loading,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
