"use client";

import { useEffect, useState, useMemo } from "react";
import dynamic from "next/dynamic";
import { fetchIssues } from "@/app/lib/api";
import type { IssueSummary } from "@/app/lib/types";
import { CATEGORY_LABELS, STATUS_LABELS } from "@/app/lib/types";

// Dynamically import map to avoid SSR issues with Leaflet
const MapContainer = dynamic(
  () => import("react-leaflet").then((mod) => mod.MapContainer),
  { ssr: false }
);
const TileLayer = dynamic(
  () => import("react-leaflet").then((mod) => mod.TileLayer),
  { ssr: false }
);
const CircleMarker = dynamic(
  () => import("react-leaflet").then((mod) => mod.CircleMarker),
  { ssr: false }
);
const Popup = dynamic(
  () => import("react-leaflet").then((mod) => mod.Popup),
  { ssr: false }
);

function getMarkerColor(priority: number): string {
  if (priority >= 8) return "#ef4444";
  if (priority >= 5) return "#eab308";
  return "#22c55e";
}

export default function MapPage() {
  const [issues, setIssues] = useState<IssueSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [isClient, setIsClient] = useState(false);

  useEffect(() => {
    setIsClient(true);
    // Import leaflet CSS at runtime
    require("leaflet/dist/leaflet.css");
  }, []);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const params: Record<string, string | number | boolean> = {
          pageSize: 100,
          includeLocation: true,
        };
        if (categoryFilter) params.category = categoryFilter;
        if (statusFilter) params.status = statusFilter;
        if (priorityFilter) params.priority = priorityFilter;

        const data = await fetchIssues(params);
        setIssues(data.issues);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [categoryFilter, statusFilter, priorityFilter]);

  const filteredIssues = useMemo(
    () => issues.filter((i) => i.location && i.location.lat && i.location.lng),
    [issues]
  );

  return (
    <div className="h-[calc(100vh-4rem)] flex flex-col md:flex-row animate-fade-in">
      {/* Sidebar Filters */}
      <div className="w-full md:w-72 shrink-0 border-b md:border-b-0 md:border-r border-surface-800/50 bg-surface-900/80 p-4 md:p-6 overflow-y-auto md:max-h-full max-h-40">
        <h2 className="mb-3 md:mb-6 text-lg font-bold">Map View</h2>

        <div className="space-y-4">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-surface-400 uppercase tracking-wider">Category</label>
            <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="w-full rounded-lg border border-surface-700 bg-surface-800/50 px-3 py-2 text-sm text-surface-200 outline-none focus:border-primary-500/50">
              <option value="">All</option>
              {Object.entries(CATEGORY_LABELS).map(([k, v]) => (<option key={k} value={k}>{v}</option>))}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-surface-400 uppercase tracking-wider">Status</label>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="w-full rounded-lg border border-surface-700 bg-surface-800/50 px-3 py-2 text-sm text-surface-200 outline-none focus:border-primary-500/50">
              <option value="">All</option>
              {Object.entries(STATUS_LABELS).map(([k, v]) => (<option key={k} value={k}>{v}</option>))}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-surface-400 uppercase tracking-wider">Priority</label>
            <select value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)} className="w-full rounded-lg border border-surface-700 bg-surface-800/50 px-3 py-2 text-sm text-surface-200 outline-none focus:border-primary-500/50">
              <option value="">All</option>
              <option value="8-10">Critical (8-10)</option>
              <option value="5-7">Medium (5-7)</option>
              <option value="1-4">Low (1-4)</option>
            </select>
          </div>
        </div>

        {/* Legend */}
        <div className="mt-8">
          <h3 className="mb-3 text-xs font-medium text-surface-400 uppercase tracking-wider">Legend</h3>
          <div className="space-y-2">
            {[
              { color: "#ef4444", label: "Critical (8-10)" },
              { color: "#eab308", label: "Medium (5-7)" },
              { color: "#22c55e", label: "Low (1-4)" },
            ].map((l) => (
              <div key={l.label} className="flex items-center gap-2">
                <div className="h-3 w-3 rounded-full" style={{ background: l.color }} />
                <span className="text-xs text-surface-300">{l.label}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Stats */}
        <div className="mt-6 rounded-lg border border-surface-800 bg-surface-800/30 p-4">
          <p className="text-2xl font-bold text-white">{filteredIssues.length}</p>
          <p className="text-xs text-surface-400">issues on map</p>
        </div>
      </div>

      {/* Map */}
      <div className="flex-1 relative">
        {loading && (
          <div className="absolute inset-0 z-10 flex items-center justify-center bg-surface-950/50">
            <div className="text-surface-400 animate-pulse-soft">Loading map...</div>
          </div>
        )}
        {isClient && (
          <MapContainer
            center={[40.7128, -74.006]}
            zoom={13}
            style={{ height: "100%", width: "100%" }}
            className="z-0"
          >
            <TileLayer
              attribution='&copy; <a href="https://carto.com/">CARTO</a>'
              url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
            />
            {filteredIssues.map((issue) => (
              <CircleMarker
                key={issue.id}
                center={[issue.location!.lat, issue.location!.lng]}
                radius={8}
                pathOptions={{
                  color: getMarkerColor(issue.priority || 5),
                  fillColor: getMarkerColor(issue.priority || 5),
                  fillOpacity: 0.7,
                  weight: 2,
                }}
              >
                <Popup>
                  <div className="min-w-[200px]">
                    <p className="font-mono text-xs text-primary-400">{issue.ticket_number}</p>
                    <p className="mt-1 font-semibold text-sm">{issue.title}</p>
                    <div className="mt-2 flex items-center gap-2 text-xs">
                      <span>Priority: {issue.priority}/10</span>
                      <span>•</span>
                      <span className="capitalize">{issue.status}</span>
                    </div>
                    <a href={`/issues/${issue.id}`} className="mt-2 block text-xs text-primary-400 hover:underline">
                      View Details →
                    </a>
                  </div>
                </Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        )}
      </div>
    </div>
  );
}
