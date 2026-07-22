import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000/api',
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  
  const agencyId = localStorage.getItem('agency_id');
  if (agencyId) {
    config.headers['X-Agency-ID'] = agencyId;
  }
  
  return config;
});

export default api;
