"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { fetchIssues } from "@/app/lib/api";
import type { IssueSummary } from "@/app/lib/types";
import {
  CATEGORY_ICONS, CATEGORY_LABELS, getPriorityColor,
  getPriorityLabel, getStatusColor, STATUS_LABELS,
} from "@/app/lib/types";

export default function IssuesPage() {
  const [issues, setIssues] = useState<IssueSummary[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);

  // Filters
  const [category, setCategory] = useState("");
  const [status, setStatus] = useState("");
  const [sortBy, setSortBy] = useState("createdAt");
  const [sortOrder, setSortOrder] = useState("desc");

  const load = async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number | boolean> = {
        page,
        pageSize: 15,
        sortBy,
        sortOrder,
        includeLocation: false,
      };
      if (category) params.category = category;
      if (status) params.status = status;

      const data = await fetchIssues(params);
      setIssues(data.issues);
      setTotalCount(data.pagination.totalCount);
      setTotalPages(data.pagination.totalPages);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [page, category, status, sortBy, sortOrder]);

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 py-6 sm:py-10 animate-fade-in">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Issues</h1>
          <p className="mt-1 text-surface-400">{totalCount} total issues</p>
        </div>
      </div>

      {/* Filters */}
      <div className="mb-6 flex flex-wrap items-center gap-3">
        <select
          value={category}
          onChange={(e) => { setCategory(e.target.value); setPage(1); }}
          className="rounded-lg border border-surface-700 bg-surface-800/50 px-3 py-2 text-sm text-surface-200 outline-none focus:border-primary-500/50"
        >
          <option value="">All Categories</option>
          {Object.entries(CATEGORY_LABELS).map(([k, v]) => (
            <option key={k} value={k}>{v}</option>
          ))}
        </select>

        <select
          value={status}
          onChange={(e) => { setStatus(e.target.value); setPage(1); }}
          className="rounded-lg border border-surface-700 bg-surface-800/50 px-3 py-2 text-sm text-surface-200 outline-none focus:border-primary-500/50"
        >
          <option value="">All Statuses</option>
          {Object.entries(STATUS_LABELS).map(([k, v]) => (
            <option key={k} value={k}>{v}</option>
          ))}
        </select>

        <select
          value={`${sortBy}-${sortOrder}`}
          onChange={(e) => {
            const [s, o] = e.target.value.split("-");
            setSortBy(s); setSortOrder(o); setPage(1);
          }}
          className="rounded-lg border border-surface-700 bg-surface-800/50 px-3 py-2 text-sm text-surface-200 outline-none focus:border-primary-500/50"
        >
          <option value="createdAt-desc">Newest First</option>
          <option value="createdAt-asc">Oldest First</option>
          <option value="priority-desc">Highest Priority</option>
          <option value="priority-asc">Lowest Priority</option>
          <option value="ticketNumber-desc">Ticket # (desc)</option>
          <option value="ticketNumber-asc">Ticket # (asc)</option>
        </select>
      </div>

      {/* Table */}
      <div className="glass-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-surface-700 text-xs uppercase tracking-wider text-surface-400">
                <th className="p-4">Ticket</th>
                <th className="p-4">Title</th>
                <th className="p-4">Category</th>
                <th className="p-4">Priority</th>
                <th className="p-4">Status</th>
                <th className="p-4 hidden lg:table-cell">Department</th>
                <th className="p-4 hidden md:table-cell">Created</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                [...Array(5)].map((_, i) => (
                  <tr key={i} className="border-b border-surface-800/50">
                    {[...Array(7)].map((_, j) => (
                      <td key={j} className="p-4"><div className="h-4 w-24 rounded shimmer" /></td>
                    ))}
                  </tr>
                ))
              ) : issues.length === 0 ? (
                <tr><td colSpan={7} className="p-8 text-center text-surface-500">No issues found.</td></tr>
              ) : (
                issues.map((issue) => (
                  <tr key={issue.id} className="border-b border-surface-800/50 hover:bg-surface-800/30 transition-colors cursor-pointer">
                    <td className="p-4">
                      <Link href={`/issues/${issue.id}`} className="font-mono text-primary-400 hover:underline">
                        {issue.ticket_number}
                      </Link>
                    </td>
                    <td className="p-4 max-w-xs truncate font-medium">{issue.title}</td>
                    <td className="p-4">
                      <span className="inline-flex items-center gap-1.5 text-surface-300">
                        {CATEGORY_ICONS[issue.category || "other"]}
                        {CATEGORY_LABELS[issue.category || "other"]}
                      </span>
                    </td>
                    <td className="p-4">
                      {issue.priority && (
                        <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${getPriorityColor(issue.priority)}`}>
                          {issue.priority}/10 — {getPriorityLabel(issue.priority)}
                        </span>
                      )}
                    </td>
                    <td className="p-4">
                      <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${getStatusColor(issue.status)}`}>
                        {STATUS_LABELS[issue.status] || issue.status}
                      </span>
                    </td>
                    <td className="p-4 text-surface-400 hidden lg:table-cell">{issue.department_name || "—"}</td>
                    <td className="p-4 text-surface-500 text-xs hidden md:table-cell">
                      {new Date(issue.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="mt-6 flex items-center justify-center gap-2">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="rounded-lg border border-surface-700 bg-surface-800/50 px-3 py-1.5 text-sm text-surface-300 disabled:opacity-40 hover:bg-surface-700 transition-colors"
          >
            ← Previous
          </button>
          <span className="text-sm text-surface-400">
            Page {page} of {totalPages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="rounded-lg border border-surface-700 bg-surface-800/50 px-3 py-1.5 text-sm text-surface-300 disabled:opacity-40 hover:bg-surface-700 transition-colors"
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}
