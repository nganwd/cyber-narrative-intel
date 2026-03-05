"use client";

import { useEffect, useState } from "react";
import Sidebar from "@/components/Sidebar";
import TopBar from "@/components/TopBar";
import IncidentCard from "@/components/IncidentCard";
import { fetchIncidents, triggerIngestion, type Incident, type IngestionResult } from "@/lib/api";

export default function DashboardPage() {
    const [incidents, setIncidents] = useState<Incident[]>([]);
    const [loading, setLoading] = useState(true);
    const [ingesting, setIngesting] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [ingestionMsg, setIngestionMsg] = useState<string | null>(null);
    const [statusFilter, setStatusFilter] = useState<string>("");
    const [sortBy, setSortBy] = useState<string>("-urgency_score");

    async function loadIncidents() {
        try {
            setLoading(true);
            setError(null);
            const res = await fetchIncidents({
                page: 1,
                limit: 50,
                status: statusFilter || undefined,
                sort: sortBy,
            });
            setIncidents(res.data);
        } catch (e: unknown) {
            setError(e instanceof Error ? e.message : "Failed to load incidents");
        } finally {
            setLoading(false);
        }
    }

    async function handleIngest(type: "rss" | "gdelt" | "all") {
        try {
            setIngesting(true);
            setIngestionMsg(null);
            const result: IngestionResult = await triggerIngestion(type);
            setIngestionMsg(result.message);
            // Reload incidents after ingestion
            await loadIncidents();
        } catch (e: unknown) {
            setIngestionMsg(e instanceof Error ? e.message : "Ingestion failed");
        } finally {
            setIngesting(false);
        }
    }

    useEffect(() => {
        loadIncidents();
    }, [statusFilter, sortBy]);

    return (
        <div className="app-layout">
            <Sidebar />
            <div className="main-content">
                <TopBar />
                <div className="page-content">
                    <div className="section-header">
                        <div>
                            <h1 className="page-title">Incident Queue</h1>
                            <p className="page-subtitle">
                                Active cyber incidents sorted by urgency and local relevance
                            </p>
                        </div>
                        <div style={{ display: "flex", gap: "var(--space-sm)" }}>
                            <button
                                className="btn btn-sm"
                                onClick={() => handleIngest("all")}
                                disabled={ingesting}
                            >
                                {ingesting ? "⏳ Ingesting..." : "🔄 Ingest Now"}
                            </button>
                            <button className="btn btn-primary btn-sm" onClick={loadIncidents}>
                                ↻ Refresh
                            </button>
                        </div>
                    </div>

                    {ingestionMsg && (
                        <div
                            style={{
                                padding: "var(--space-sm) var(--space-md)",
                                background: "var(--accent-blue-glow)",
                                border: "1px solid rgba(59, 130, 246, 0.2)",
                                borderRadius: "var(--radius-md)",
                                marginBottom: "var(--space-md)",
                                fontSize: "var(--text-sm)",
                                color: "var(--accent-blue)",
                            }}
                        >
                            ℹ️ {ingestionMsg}
                        </div>
                    )}

                    {/* Filter bar */}
                    <div className="filter-bar">
                        <select
                            className="filter-select"
                            value={statusFilter}
                            onChange={(e) => setStatusFilter(e.target.value)}
                        >
                            <option value="">All Statuses</option>
                            <option value="emerging">Emerging</option>
                            <option value="active">Active</option>
                            <option value="stabilizing">Stabilizing</option>
                            <option value="resolved">Resolved</option>
                        </select>

                        <select
                            className="filter-select"
                            value={sortBy}
                            onChange={(e) => setSortBy(e.target.value)}
                        >
                            <option value="-urgency_score">Urgency (High → Low)</option>
                            <option value="-local_relevance_score">Local Relevance (High → Low)</option>
                            <option value="-ambiguity_risk_score">Ambiguity Risk (High → Low)</option>
                            <option value="-last_material_change_at">Last Updated</option>
                            <option value="-created_at">Newest First</option>
                        </select>

                        <div style={{ flex: 1 }} />

                        <span
                            style={{
                                fontSize: "var(--text-xs)",
                                color: "var(--text-muted)",
                                fontFamily: "var(--font-mono)",
                            }}
                        >
                            {incidents.length} incidents
                        </span>
                    </div>

                    {/* Content */}
                    {loading ? (
                        <div className="loading-center">
                            <div className="spinner" />
                        </div>
                    ) : error ? (
                        <div className="empty-state">
                            <div className="empty-icon">⚠️</div>
                            <h3>Connection Error</h3>
                            <p style={{ color: "var(--text-muted)", maxWidth: 400, margin: "0 auto" }}>
                                {error}
                            </p>
                            <button
                                className="btn btn-primary"
                                onClick={loadIncidents}
                                style={{ marginTop: "var(--space-md)" }}
                            >
                                Retry
                            </button>
                        </div>
                    ) : incidents.length === 0 ? (
                        <div className="empty-state">
                            <div className="empty-icon">🛡️</div>
                            <h3>No Incidents Yet</h3>
                            <p style={{ color: "var(--text-muted)", maxWidth: 400, margin: "0 auto" }}>
                                Run an ingestion to start collecting cyber incident intelligence.
                                Click &quot;Ingest Now&quot; above to fetch articles from configured sources.
                            </p>
                            <button
                                className="btn btn-primary"
                                onClick={() => handleIngest("all")}
                                disabled={ingesting}
                                style={{ marginTop: "var(--space-md)" }}
                            >
                                {ingesting ? "Ingesting..." : "🚀 Start First Ingestion"}
                            </button>
                        </div>
                    ) : (
                        <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-sm)" }}>
                            {incidents.map((incident, i) => (
                                <IncidentCard key={incident.incident_id} incident={incident} index={i} />
                            ))}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
