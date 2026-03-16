import axios from "axios";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" },
});

export default api;

// ─── Dashboard ───
export const fetchStats = () => api.get("/api/dashboard/stats").then(r => r.data);
export const fetchByCategory = () => api.get("/api/dashboard/by-category").then(r => r.data);
export const fetchByPriority = () => api.get("/api/dashboard/by-priority").then(r => r.data);
export const fetchTrend = (period = "week") => api.get(`/api/dashboard/trend?period=${period}`).then(r => r.data);
export const fetchHeatmap = () => api.get("/api/dashboard/heatmap").then(r => r.data);
export const fetchDepartmentPerf = () => api.get("/api/dashboard/departments").then(r => r.data);

// ─── Issues ───
export const fetchIssues = (params: Record<string, string | number | boolean>) =>
  api.get("/api/issues", { params }).then(r => r.data);

export const fetchIssue = (id: string) =>
  api.get(`/api/issues/${id}`).then(r => r.data);

export const updateIssueStatus = (id: string, status: string, performedBy = "coordinator", notes?: string) =>
  api.patch(`/api/issues/${id}/status`, { status, performed_by: performedBy, notes }).then(r => r.data);

// ─── Departments ───
export const fetchDepartments = () => api.get("/api/departments").then(r => r.data);

// ─── Chat ───
export const sendChatMessage = (sessionId: string, message: string, context?: Record<string, unknown>) =>
  api.post("/api/chat", { session_id: sessionId, message, context }).then(r => r.data);

// ─── Reports ───
export const submitReport = (formData: FormData) =>
  api.post("/api/reports", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  }).then(r => r.data);
