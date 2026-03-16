"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { fetchIssue, updateIssueStatus } from "@/app/lib/api";
import type { IssueDetail } from "@/app/lib/types";
import {
  CATEGORY_ICONS, CATEGORY_LABELS, getPriorityColor,
  getPriorityLabel, getStatusColor, STATUS_LABELS,
} from "@/app/lib/types";

export default function IssueDetailPage() {
  const params = useParams();
  const router = useRouter();
  const issueId = params.id as string;
  const [issue, setIssue] = useState<IssueDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);

  useEffect(() => {
    if (!issueId) return;
    fetchIssue(issueId)
      .then(setIssue)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [issueId]);

  const handleStatusChange = async (newStatus: string) => {
    if (!issue || updating) return;
    setUpdating(true);
    try {
      await updateIssueStatus(issue.id, newStatus);
      const updated = await fetchIssue(issue.id);
      setIssue(updated);
    } catch (e) {
      console.error(e);
    } finally {
      setUpdating(false);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl px-6 py-10">
        <div className="glass-card h-96 shimmer" />
      </div>
    );
  }

  if (!issue) {
    return (
      <div className="mx-auto max-w-5xl px-6 py-10 text-center text-surface-400">
        Issue not found.
      </div>
    );
  }

  const slaDeadline = issue.sla_deadline ? new Date(issue.sla_deadline) : null;
  const now = new Date();
  const slaOverdue = slaDeadline && slaDeadline < now && issue.status !== "resolved";

  return (
    <div className="mx-auto max-w-5xl px-4 sm:px-6 py-6 sm:py-10 animate-fade-in">
      {/* Back button */}
      <button onClick={() => router.push("/issues")} className="mb-6 text-sm text-surface-400 hover:text-white transition-colors">
        ← Back to Issues
      </button>

      {/* Header */}
      <div className="glass-card p-6 mb-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-sm font-mono text-primary-400 mb-1">{issue.ticket_number}</p>
            <h1 className="text-xl sm:text-2xl font-bold">{issue.title}</h1>
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <span className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-medium ${getStatusColor(issue.status)}`}>
                {STATUS_LABELS[issue.status] || issue.status}
              </span>
              {issue.priority && (
                <span className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-medium ${getPriorityColor(issue.priority)}`}>
                  Priority {issue.priority}/10 — {getPriorityLabel(issue.priority)}
                </span>
              )}
              {issue.category && (
                <span className="inline-flex items-center gap-1.5 text-sm text-surface-300">
                  {CATEGORY_ICONS[issue.category]} {CATEGORY_LABELS[issue.category]}
                  {issue.sub_category && <span className="text-surface-500">/ {issue.sub_category}</span>}
                </span>
              )}
              {issue.report_count > 1 && (
                <span className="inline-flex items-center rounded-full bg-accent-500/20 text-accent-300 border border-accent-500/30 px-3 py-1 text-xs font-medium">
                  {issue.report_count} reports
                </span>
              )}
            </div>
          </div>

          {/* Status update buttons */}
          <div className="flex flex-wrap items-center gap-2">
            {["open", "in-progress", "resolved"].map((s) => (
              <button
                key={s}
                onClick={() => handleStatusChange(s)}
                disabled={issue.status === s || updating}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-all disabled:opacity-30 ${
                  issue.status === s ? "bg-primary-600 text-white" : "border border-surface-700 bg-surface-800/50 text-surface-300 hover:bg-surface-700"
                }`}
              >
                {STATUS_LABELS[s]}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Main content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Description */}
          <div className="glass-card p-6">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-surface-400 mb-3">Description</h2>
            <p className="text-surface-200 leading-relaxed whitespace-pre-wrap">{issue.description}</p>
          </div>

          {/* AI Analysis */}
          {issue.ai_analysis && (
            <div className="glass-card p-6">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-surface-400 mb-3">🤖 AI Analysis</h2>
              <div className="space-y-3">
                {issue.ai_analysis.confidence !== undefined && issue.ai_analysis.confidence !== null && (
                  <div className="flex items-center gap-3">
                    <span className="text-sm text-surface-400">Confidence:</span>
                    <div className="flex items-center gap-2">
                      <div className="h-2 w-32 rounded-full bg-surface-700 overflow-hidden">
                        <div className="h-full rounded-full bg-emerald-500" style={{ width: `${issue.ai_analysis.confidence * 100}%` }} />
                      </div>
                      <span className="text-sm text-emerald-400">{(issue.ai_analysis.confidence * 100).toFixed(0)}%</span>
                    </div>
                  </div>
                )}
                {issue.ai_analysis.reasoning && (
                  <div>
                    <span className="text-sm text-surface-400">Reasoning:</span>
                    <p className="mt-1 text-sm text-surface-300">{issue.ai_analysis.reasoning}</p>
                  </div>
                )}
                {issue.priority_reasoning && (
                  <div>
                    <span className="text-sm text-surface-400">Priority Reasoning:</span>
                    <p className="mt-1 text-sm text-surface-300">{issue.priority_reasoning}</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Activity Log */}
          {issue.activity_log.length > 0 && (
            <div className="glass-card p-6">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-surface-400 mb-4">Activity Log</h2>
              <div className="space-y-4">
                {issue.activity_log.map((entry) => (
                  <div key={entry.id} className="flex gap-3">
                    <div className="flex flex-col items-center">
                      <div className="h-2.5 w-2.5 rounded-full bg-primary-500 mt-1.5" />
                      <div className="w-px flex-1 bg-surface-700" />
                    </div>
                    <div className="pb-4">
                      <p className="text-sm font-medium text-surface-200 capitalize">
                        {entry.action.replace(/_/g, " ")}
                      </p>
                      {entry.details && <p className="mt-0.5 text-xs text-surface-400">{entry.details}</p>}
                      <p className="mt-1 text-xs text-surface-500">
                        {new Date(entry.timestamp).toLocaleString()} • {entry.performed_by}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Department & SLA */}
          <div className="glass-card p-6">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-surface-400 mb-3">Assignment</h2>
            <div className="space-y-3">
              {issue.department && (
                <div>
                  <span className="text-xs text-surface-500">Department</span>
                  <p className="text-sm font-medium text-white">{issue.department.name}</p>
                  {issue.department.contact_email && (
                    <p className="text-xs text-primary-400">{issue.department.contact_email}</p>
                  )}
                </div>
              )}
              {slaDeadline && (
                <div>
                  <span className="text-xs text-surface-500">SLA Deadline</span>
                  <p className={`text-sm font-medium ${slaOverdue ? "text-red-400" : "text-surface-200"}`}>
                    {slaDeadline.toLocaleString()}
                    {slaOverdue && " ⚠️ OVERDUE"}
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Contact */}
          {issue.contact_info && (issue.contact_info.name || issue.contact_info.email) && (
            <div className="glass-card p-6">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-surface-400 mb-3">Reporter</h2>
              <div className="space-y-2 text-sm">
                {issue.contact_info.name && <p className="text-surface-200">{issue.contact_info.name}</p>}
                {issue.contact_info.email && <p className="text-primary-400">{issue.contact_info.email}</p>}
                {issue.contact_info.phone && <p className="text-surface-300">{issue.contact_info.phone}</p>}
              </div>
            </div>
          )}

          {/* Timestamps */}
          <div className="glass-card p-6">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-surface-400 mb-3">Timeline</h2>
            <div className="space-y-2 text-xs text-surface-400">
              <p>Created: {new Date(issue.created_at).toLocaleString()}</p>
              <p>Updated: {new Date(issue.updated_at).toLocaleString()}</p>
              {issue.resolved_at && <p className="text-emerald-400">Resolved: {new Date(issue.resolved_at).toLocaleString()}</p>}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
