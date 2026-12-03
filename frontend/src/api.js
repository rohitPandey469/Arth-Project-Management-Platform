import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000/api",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("arth_access");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => {
    if (response.data?.success === true && "data" in response.data) {
      response.data = response.data.data;
    }
    return response;
  },
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("arth_access");
      localStorage.removeItem("arth_refresh");
      localStorage.removeItem("arth_user");
      window.dispatchEvent(new Event("arth:session-expired"));
    }
    return Promise.reject(error);
  },
);

export function errorMessage(error) {
  const data = error.response?.data;
  if (typeof data?.message === "string") return data.message;
  if (typeof data?.detail === "string") return data.detail;
  if (data?.details && typeof data.details === "object") {
    const first = Object.values(data.details).flat()[0];
    if (typeof first === "string") return first;
  }
  if (data && typeof data === "object") {
    const first = Object.values(data).flat()[0];
    if (typeof first === "string") return first;
  }
  return error.message || "Something went wrong. Please try again.";
}
