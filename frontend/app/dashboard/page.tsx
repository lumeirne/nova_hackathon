"use client";

import { useEffect, useState } from "react";
import {
  PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip,
  LineChart, Line, ResponsiveContainer, CartesianGrid, Legend,
} from "recharts";
import {
  fetchStats, fetchByCategory, fetchByPriority,
  fetchTrend, fetchDepartmentPerf,
} from "@/app/lib/api";
import type {
  DashboardStats, CategoryData, PriorityData,
  TrendData, DepartmentPerformance,
} from "@/app/lib/types";

const PIE_COLORS = ["#818cf8", "#e879f9", "#22d3ee", "#fb923c", "#34d399", "#f472b6", "#a78bfa", "#fbbf24"];

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [categoryData, setCategoryData] = useState<CategoryData[]>([]);
  const [priorityData, setPriorityData] = useState<PriorityData[]>([]);
  const [trendData, setTrendData] = useState<TrendData[]>([]);
  const [deptData, setDeptData] = useState<DepartmentPerformance[]>([]);
  const [loading, setLoading] = useState(true);

  const loadAll = async () => {
    try {
      const [s, c, p, t, d] = await Promise.all([
        fetchStats(),
        fetchByCategory(),
        fetchByPriority(),
        fetchTrend("month"),
        fetchDepartmentPerf(),
      ]);
      setStats(s);
      setCategoryData(c.data || []);
      setPriorityData(p.data || []);
      setTrendData(t.data || []);
      setDeptData(d.departments || []);
    } catch (e) {
      console.error("Failed to fetch dashboard data", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
    const interval = setInterval(loadAll, 30000);
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl px-6 py-10">
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="glass-card h-32 shimmer" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-6 py-10 animate-fade-in">
      {/* Header */}
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
          <p className="mt-1 text-surface-400">Real-time overview of city issues</p>
        </div>
        <span className="text-xs text-surface-500">
          Auto-refreshing every 30s
        </span>
      </div>

      {/* Stats Cards */}
      <div className="mb-8 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard label="Total Issues" value={stats?.total ?? 0} color="text-white" />
        <StatCard label="Open" value={stats?.open ?? 0} color="text-blue-400" />
        <StatCard label="In Progress" value={stats?.in_progress ?? 0} color="text-amber-400" />
        <StatCard label="Resolved" value={stats?.resolved ?? 0} color="text-emerald-400" />
        <StatCard
          label="Avg Resolution"
          value={`${(stats?.avg_resolution_time_hours ?? 0).toFixed(1)}h`}
          color="text-purple-400"
        />
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Category Distribution */}
        <div className="glass-card p-6">
          <h2 className="mb-4 text-lg font-semibold">Category Distribution</h2>
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie data={categoryData} dataKey="count" nameKey="category" cx="50%" cy="50%" outerRadius={100} innerRadius={50} paddingAngle={3} strokeWidth={0}>
                {categoryData.map((_, idx) => (
                  <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, color: "#f1f5f9" }} />
              <Legend wrapperStyle={{ color: "#94a3b8", fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Priority Distribution */}
        <div className="glass-card p-6">
          <h2 className="mb-4 text-lg font-semibold">Priority Distribution</h2>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={priorityData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="priority" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} />
              <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, color: "#f1f5f9" }} />
              <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                {priorityData.map((entry, idx) => (
                  <Cell key={idx} fill={entry.priority >= 8 ? "#ef4444" : entry.priority >= 5 ? "#eab308" : "#22c55e"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Submission Trends */}
        <div className="glass-card p-6 lg:col-span-2">
          <h2 className="mb-4 text-lg font-semibold">Submission Trend (Last 30 Days)</h2>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} tickFormatter={(v) => v.slice(5)} />
              <YAxis stroke="#94a3b8" fontSize={12} />
              <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, color: "#f1f5f9" }} />
              <Line type="monotone" dataKey="count" stroke="#818cf8" strokeWidth={2} dot={{ fill: "#818cf8", r: 3 }} activeDot={{ r: 5 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Department Performance */}
      <div className="mt-6 glass-card p-6">
        <h2 className="mb-4 text-lg font-semibold">Department Performance</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-surface-700 text-surface-400 text-xs uppercase tracking-wider">
                <th className="pb-3 pr-4">Department</th>
                <th className="pb-3 pr-4">Assigned</th>
                <th className="pb-3 pr-4">Resolved</th>
                <th className="pb-3 pr-4">Resolution Rate</th>
                <th className="pb-3">Avg Time</th>
              </tr>
            </thead>
            <tbody>
              {deptData.map((dept) => (
                <tr key={dept.id} className="border-b border-surface-800/50 hover:bg-surface-800/30 transition-colors">
                  <td className="py-3 pr-4 font-medium">{dept.name}</td>
                  <td className="py-3 pr-4 text-surface-300">{dept.assigned_count}</td>
                  <td className="py-3 pr-4 text-surface-300">{dept.resolved_count}</td>
                  <td className="py-3 pr-4">
                    <div className="flex items-center gap-2">
                      <div className="h-1.5 w-20 rounded-full bg-surface-700 overflow-hidden">
                        <div className="h-full rounded-full bg-primary-500" style={{ width: `${dept.resolution_rate}%` }} />
                      </div>
                      <span className="text-surface-300">{dept.resolution_rate}%</span>
                    </div>
                  </td>
                  <td className="py-3 text-surface-300">{dept.avg_resolution_time_hours.toFixed(1)}h</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function StatCard({ label, value, color }: { label: string; value: number | string; color: string }) {
  return (
    <div className="stat-card">
      <span className="stat-label">{label}</span>
      <span className={`stat-value ${color}`}>{value}</span>
    </div>
  );
}
