import React, { createContext, useState, useEffect } from 'react';
import api from '../services/api';

export const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [memberships, setMemberships] = useState([]);
  const [currentAgency, setCurrentAgency] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initAuth = async () => {
      const token = localStorage.getItem('access_token');
      if (token) {
        try {
          const res = await api.get('/auth/me');
          setUser(res.data);
          
          // In a real app we'd fetch memberships again or store them in state
          // For now we rely on the login response to set them, or fetch them if needed.
          // Since there is no /auth/memberships endpoint, we can store them in localStorage
          const storedMemberships = JSON.parse(localStorage.getItem('memberships') || '[]');
          setMemberships(storedMemberships);
          
          const storedAgencyId = localStorage.getItem('agency_id');
          if (storedAgencyId) {
            const agency = storedMemberships.find(m => m.agency_id === storedAgencyId);
            if (agency) setCurrentAgency(agency);
          }
        } catch (error) {
          console.error("Auth failed", error);
          logout();
        }
      }
      setLoading(false);
    };
    initAuth();
  }, []);

  const login = async (email, password) => {
    const formData = new FormData();
    formData.append('username', email);
    formData.append('password', password);
    
    const res = await api.post('/auth/login', formData);
    const { access_token, user, memberships } = res.data;
    
    localStorage.setItem('access_token', access_token);
    localStorage.setItem('memberships', JSON.stringify(memberships));
    
    setUser(user);
    setMemberships(memberships);
    
    if (memberships.length > 0) {
      setCurrentAgency(memberships[0]);
      localStorage.setItem('agency_id', memberships[0].agency_id);
    }
    return res.data;
  };

  const logout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('agency_id');
    localStorage.removeItem('memberships');
    setUser(null);
    setMemberships([]);
    setCurrentAgency(null);
  };

  const switchAgency = (agencyId) => {
    const newAgency = memberships.find(m => m.agency_id === agencyId);
    if (newAgency) {
      setCurrentAgency(newAgency);
      localStorage.setItem('agency_id', agencyId);
      window.location.reload(); // Quick way to refresh all state based on new context
    }
  };

  return (
    <AuthContext.Provider value={{ user, memberships, currentAgency, login, logout, switchAgency, loading }}>
      {children}
    </AuthContext.Provider>
  );
};
