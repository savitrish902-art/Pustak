import axios from 'axios';

// Base API client pointing to our FastAPI backend
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: Automatically attaches the JWT Bearer token if present
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('pustak_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor: Handles 401 Unauthorized globally
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const requestPath = error.config?.url || '';
    if (error.response?.status === 401 && !['/auth/login', '/auth/login-oauth2', '/auth/change-password'].includes(requestPath)) {
      // If token expired or invalid, remove it
      localStorage.removeItem('pustak_token');
      localStorage.removeItem('pustak_user');
    }
    return Promise.reject(error);
  }
);

export default api;
