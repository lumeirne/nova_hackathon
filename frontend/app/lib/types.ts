// Types matching the backend API schemas

export interface Location {
  lat: number;
  lng: number;
  address?: string;
}

export interface ContactInfo {
  name?: string;
  email?: string;
  phone?: string;
}

export interface ActivityLogEntry {
  id: string;
  action: string;
  details?: string;
  performed_by: string;
  timestamp: string;
}

export interface IssueSummary {
  id: string;
  ticket_number: string;
  title: string;
  category?: string;
  sub_category?: string;
  priority?: number;
  status: string;
  department_name?: string;
  location?: Location;
  report_count: number;
  created_at: string;
  sla_deadline?: string;
}

export interface AIAnalysis {
  category?: string;
  sub_category?: string;
  confidence?: number;
  reasoning?: string;
}

export interface DepartmentInfo {
  id: string;
  name: string;
  contact_email?: string;
}

export interface IssueDetail {
  id: string;
  ticket_number: string;
  title: string;
  description: string;
  category?: string;
  sub_category?: string;
  priority?: number;
  priority_reasoning?: string;
  status: string;
  location?: Location;
  images: string[];
  ai_analysis?: AIAnalysis;
  department?: DepartmentInfo;
  sla_deadline?: string;
  report_count: number;
  duplicate_of_id?: string;
  contact_info?: ContactInfo;
  created_at: string;
  updated_at: string;
  resolved_at?: string;
  activity_log: ActivityLogEntry[];
}

export interface IssueListResponse {
  issues: IssueSummary[];
  pagination: {
    page: number;
    pageSize: number;
    totalCount: number;
    totalPages: number;
  };
}

export interface DashboardStats {
  total: number;
  open: number;
  in_progress: number;
  resolved: number;
  avg_resolution_time_hours: number;
  last_updated: string;
}

export interface CategoryData {
  category: string;
  count: number;
  percentage: number;
}

export interface PriorityData {
  priority: number;
  count: number;
}

export interface TrendData {
  date: string;
  count: number;
}

export interface HeatmapData {
  lat: number;
  lng: number;
  intensity: number;
}

export interface DepartmentPerformance {
  id: string;
  name: string;
  assigned_count: number;
  resolved_count: number;
  resolution_rate: number;
  avg_resolution_time_hours: number;
}

export interface Department {
  id: string;
  name: string;
  description?: string;
  contact_email?: string;
  categories: string[];
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  context?: Record<string, unknown>;
}

export interface ChatResponse {
  reply: string;
  next_step: string;
  collected_data: Record<string, unknown>;
}

export type IssueStatus = "open" | "in-progress" | "resolved";
export type IssueCategory = "roads" | "water" | "lighting" | "sanitation" | "parks" | "traffic" | "buildings" | "other";

export const CATEGORY_LABELS: Record<string, string> = {
  roads: "Roads & Transport",
  water: "Water & Sewage",
  lighting: "Street Lighting",
  sanitation: "Sanitation",
  parks: "Parks & Recreation",
  traffic: "Traffic",
  buildings: "Buildings",
  other: "Other",
};

export const CATEGORY_ICONS: Record<string, string> = {
  roads: "🛣️",
  water: "💧",
  lighting: "💡",
  sanitation: "🗑️",
  parks: "🌳",
  traffic: "🚦",
  buildings: "🏢",
  other: "📋",
};

export const STATUS_LABELS: Record<string, string> = {
  open: "Open",
  "in-progress": "In Progress",
  resolved: "Resolved",
};

export function getPriorityLabel(p: number): string {
  if (p >= 8) return "Critical";
  if (p >= 5) return "Medium";
  return "Low";
}

export function getPriorityColor(p: number): string {
  if (p >= 8) return "priority-critical";
  if (p >= 5) return "priority-medium";
  return "priority-low";
}

export function getStatusColor(s: string): string {
  if (s === "open") return "status-open";
  if (s === "in-progress") return "status-in-progress";
  return "status-resolved";
}
