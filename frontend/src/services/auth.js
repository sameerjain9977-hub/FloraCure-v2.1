import axios from 'axios';
import { API_BASE_URL } from './apiBase';

const API_BASE = API_BASE_URL;

export const authClient = axios.create({
  baseURL: `${API_BASE}/auth`,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
});

// Storage keys
const ACCESS_TOKEN_KEY = 'floracure_access_token';
const REFRESH_TOKEN_KEY = 'floracure_refresh_token';

export const getAccessToken = () => localStorage.getItem(ACCESS_TOKEN_KEY);
export const getRefreshToken = () => localStorage.getItem(REFRESH_TOKEN_KEY);

export const setTokens = (accessToken, refreshToken) => {
  localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  if (refreshToken) {
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  }
};

export const clearTokens = () => {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
};

// Share one refresh request across auth and application API clients so concurrent
// 401 responses do not race to rotate the same refresh token.
let refreshPromise = null;

export const refreshAccessToken = () => {
  if (!refreshPromise) {
    const refreshToken = getRefreshToken();
    if (!refreshToken) {
      clearTokens();
      return Promise.reject(new Error('No refresh token is available.'));
    }

    refreshPromise = axios
      .post(`${API_BASE}/auth/refresh`, { refresh_token: refreshToken })
      .then(({ data }) => {
        setTokens(data.access_token, data.refresh_token);
        return data.access_token;
      })
      .catch((error) => {
        clearTokens();
        throw error;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
};

// Request Interceptor: Attach bearer token
authClient.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response Interceptor: Handle transparent 401 token refresh
authClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !originalRequest.url?.includes('/login') &&
      !originalRequest.url?.includes('/refresh')
    ) {
      originalRequest._retry = true;
      try {
        const accessToken = await refreshAccessToken();
        originalRequest.headers.Authorization = `Bearer ${accessToken}`;
        return authClient(originalRequest);
      } catch (refreshErr) {
        return Promise.reject(refreshErr);
      }
    }
    return Promise.reject(error);
  }
);

export const registerUser = async (email, password, fullName) => {
  const { data } = await authClient.post('/register', {
    email,
    password,
    full_name: fullName,
  });
  return data;
};

export const loginUser = async (email, password) => {
  const { data } = await authClient.post('/login', { email, password });
  setTokens(data.access_token, data.refresh_token);
  return data;
};

export const logoutUser = async () => {
  const refreshTok = getRefreshToken();
  if (refreshTok) {
    try {
      await authClient.post('/logout', { refresh_token: refreshTok });
    } catch {
      // Ignore network errors on logout
    }
  }
  clearTokens();
};

export const fetchCurrentUser = async () => {
  const { data } = await authClient.get('/me');
  return data;
};

export const forgotPassword = async (email) => {
  const { data } = await authClient.post('/forgot-password', { email });
  return data;
};

export const resetPassword = async (token, newPassword) => {
  const { data } = await authClient.post('/reset-password', {
    token,
    new_password: newPassword,
  });
  return data;
};

export const updateProfile = async (fullName) => {
  const { data } = await authClient.patch('/profile', { full_name: fullName });
  return data;
};

export const changePassword = async (currentPassword, newPassword) => {
  const { data } = await authClient.post('/change-password', {
    current_password: currentPassword,
    new_password: newPassword,
  });
  return data;
};

export const getUserPreferences = async () => {
  const { data } = await authClient.get('/preferences');
  return data;
};

export const saveUserPreferences = async (preferences) => {
  const { data } = await authClient.put('/preferences', preferences);
  return data;
};
