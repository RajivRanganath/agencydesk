import axios from 'axios';

const api = axios.create({
  // Same address as the page. In development Vite passes /api on to the backend.
  baseURL: import.meta.env.VITE_API_URL || '/api',
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;

  const agencyId = localStorage.getItem('agency_id');
  if (agencyId) config.headers['X-Agency-ID'] = agencyId;

  return config;
});

export const clearSession = () => {
  ['access_token', 'agency_id', 'memberships'].forEach((key) => localStorage.removeItem(key));
};

// The session ends when it expires or when a demo copy is removed: go back to the sign-in page
api.interceptors.response.use(undefined, (error) => {
  if (error.response?.status === 401 && error.config.url !== '/auth/login') {
    clearSession();
    if (window.location.pathname !== '/login') window.location.assign('/login');
  }
  return Promise.reject(error);
});

/** What to tell the user when a request failed. */
export const reason = (error) => {
  const detail = error.response?.data?.detail;
  return typeof detail === 'string' ? detail : 'Not saved. Check your connection and try again';
};

export default api;
