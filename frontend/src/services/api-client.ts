import axios from "axios";

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Request interceptor to attach JWT access token
apiClient.interceptors.request.use((config) => {
  const isAuthEndpoint =
    config.url?.includes("/auth/login/") ||
    config.url?.includes("/auth/register/") ||
    config.url?.includes("/auth/token/refresh/") ||
    config.url?.includes("/auth/password-reset/");

  if (!isAuthEndpoint) {
    const token = localStorage.getItem("access_token");
    if (token && token !== "undefined" && token !== "null" && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// Response interceptor for unified response extraction
apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    // If a request fails with 401 due to invalid/expired token on non-login endpoints, clear stale tokens
    if (error.response?.status === 401) {
      const isLogin = error.config?.url?.includes("/auth/login/");
      if (!isLogin) {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
      }
    }

    const errorData = error.response?.data;
    if (errorData?.error) {
      const details = errorData.error.details;
      let detailedMsg = errorData.error.message;
      if (details && typeof details === "object") {
        const errorList: string[] = [];
        for (const [key, val] of Object.entries(details)) {
          const msg = Array.isArray(val) ? val.join(", ") : String(val);
          errorList.push(`${key}: ${msg}`);
        }
        if (errorList.length > 0) {
          detailedMsg = errorList.join(" | ");
        }
      }
      const customErr: any = new Error(detailedMsg || "Request failed");
      customErr.code = errorData.error.code;
      customErr.details = details;
      return Promise.reject(customErr);
    }
    const customErr: any = new Error(errorData?.message || error.message || "Request failed");
    customErr.details = errorData?.details;
    return Promise.reject(customErr);
  }
);
