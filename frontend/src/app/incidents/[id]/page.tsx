"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import TopBar from "@/components/TopBar";
import { fetchIncident, type IncidentDetail, type DocumentBrief } from "@/lib/api";

function formatDate(dateStr: string | null): string {
    if (!dateStr) return "—";
    return new Date(dateStr).toLocaleString("en-SG", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
    });
}

function getScoreClass(value: number): string {
    if (value >= 0.7) return "high";
    if (value >= 0.4) return "medium";
    return "low";
}

function ScorePill({ label, value }: { label: string; value: number }) {
    return (
        <div className={`score-pill ${getScoreClass(value)}`}>
            <span className="score-label">{label}</span>
            <span className="score-value">{(value * 100).toFixed(0)}</span>
        </div>
    );
}

function getTierBadge(tier: string | null) {
    if (!tier) return null;
    return <span className={`badge badge-${tier.toLowerCase()}`}>{tier}</span>;
}

export default function IncidentDetailPage() {
    const params = useParams();
    const incidentId = params?.id as string;

    const [incident, setIncident] = useState<IncidentDetail | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [activeTab, setActiveTab] = useState<string>("brief");

    useEffect(() => {
        if (!incidentId) return;
        (async () => {
            try {
                setLoading(true);
                const data = await fetchIncident(incidentId);
                setIncident(data);
            } catch (e: unknown) {
                setError(e instanceof Error ? e.message : "Failed to load incident");
            } finally {
                setLoading(false);
            }
        })();
    }, [incidentId]);

    const tabs = [
        { id: "brief", label: "Brief", icon: "📋" },
        { id: "sources", label: "Sources", icon: "📰" },
        { id: "claims", label: "Claims", icon: "⚖️" },
        { id: "narrative", label: "Narrative", icon: "🗣️" },
        { id: "comms", label: "Comms", icon: "📢" },
        { id: "timeline", label: "Timeline", icon: "⏱️" },
    ];

    return (
        <div className="app-layout">
            <Sidebar />
            <div className="main-content">
                <TopBar />
                <div className="page-content">
                    {loading ? (
                        <div className="loading-center">
                            <div className="spinner" />
                        </div>
                    ) : error || !incident ? (
                        <div className="empty-state">
                            <div className="empty-icon">⚠️</div>
                            <h3>Failed to Load Incident</h3>
                            <p style={{ color: "var(--text-muted)" }}>{error}</p>
                        </div>
                    ) : (
                        <>
                            {/* Header */}
                            <div style={{ marginBottom: "var(--space-lg)" }}>
                                <div style={{ display: "flex", alignItems: "center", gap: "var(--space-sm)", marginBottom: "var(--space-sm)" }}>
                                    <a href="/dashboard" style={{ color: "var(--text-muted)", fontSize: "var(--text-sm)" }}>
                                        ← Back to Queue
                                    </a>
                                </div>
                                <div style={{ display: "flex", alignItems: "center", gap: "var(--space-sm)", marginBottom: "var(--space-sm)" }}>
                                    <span className={`badge badge-${incident.status}`}>{incident.status}</span>
                                    <h1 className="page-title">{incident.title}</h1>
                                </div>
                                <div className="score-group">
                                    <ScorePill label="Local Rel" value={incident.local_relevance_score} />
                                    <ScorePill label="Strategic" value={incident.strategic_relevance_score} />
                                    <ScorePill label="Urgency" value={incident.urgency_score} />
                                    <ScorePill label="Confidence" value={incident.confidence_score} />
                                    <ScorePill label="Ambiguity" value={incident.ambiguity_risk_score} />
                                </div>
                            </div>

                            {/* Tabs */}
                            <div
                                style={{
                                    display: "flex",
                                    gap: "2px",
                                    borderBottom: "1px solid var(--border-subtle)",
                                    marginBottom: "var(--space-lg)",
                                }}
                            >
                                {tabs.map((tab) => (
                                    <button
                                        key={tab.id}
                                        onClick={() => setActiveTab(tab.id)}
                                        data-testid={`tab-${tab.id}`}
                                        style={{
                                            padding: "var(--space-sm) var(--space-md)",
                                            background: activeTab === tab.id ? "var(--bg-card)" : "transparent",
                                            border: "none",
                                            borderBottom: activeTab === tab.id
                                                ? "2px solid var(--accent-blue)"
                                                : "2px solid transparent",
                                            color: activeTab === tab.id ? "var(--text-primary)" : "var(--text-muted)",
                                            fontFamily: "var(--font-body)",
                                            fontSize: "var(--text-sm)",
                                            fontWeight: 500,
                                            cursor: "pointer",
                                            transition: "all var(--transition-fast)",
                                            borderRadius: "var(--radius-sm) var(--radius-sm) 0 0",
                                        }}
                                    >
                                        {tab.icon} {tab.label}
                                    </button>
                                ))}
                            </div>

                            {/* Tab content */}
                            {activeTab === "brief" && (
                                <div className="animate-in">
                                    <div className="card" style={{ marginBottom: "var(--space-md)" }}>
                                        <h2 style={{ fontSize: "var(--text-lg)", fontWeight: 600, marginBottom: "var(--space-md)" }}>
                                            Executive Summary
                                        </h2>
                                        {incident.summary_json ? (
                                            <div>
                                                <p style={{ lineHeight: 1.7 }}>
                                                    {(incident.summary_json as Record<string, string>).executive_brief || "No summary generated yet. Run LLM synthesis to generate."}
                                                </p>
                                            </div>
                                        ) : (
                                            <p style={{ color: "var(--text-muted)", fontStyle: "italic" }}>
                                                No executive brief generated yet. This will be populated when LLM synthesis is enabled in Phase 2.
                                            </p>
                                        )}
                                        <div style={{ marginTop: "var(--space-md)", fontSize: "var(--text-xs)", color: "var(--text-muted)" }}>
                                            Created: {formatDate(incident.created_at)} · Last change: {formatDate(incident.last_material_change_at)} · {incident.doc_count} sources
                                        </div>
                                    </div>
                                </div>
                            )}

                            {activeTab === "sources" && (
                                <div className="animate-in">
                                    <div className="section-header">
                                        <div>
                                            <h2 style={{ fontSize: "var(--text-lg)" }}>Source Evidence Pack</h2>
                                            <div className="subtitle">{incident.documents.length} articles linked to this incident</div>
                                        </div>
                                    </div>

                                    {incident.documents.length === 0 ? (
                                        <div className="empty-state">
                                            <div className="empty-icon">📰</div>
                                            <h3>No Sources Yet</h3>
                                            <p style={{ color: "var(--text-muted)" }}>Articles will appear here once clustered into this incident.</p>
                                        </div>
                                    ) : (
                                        <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-sm)" }}>
                                            {incident.documents.map((doc: DocumentBrief) => (
                                                <div key={doc.doc_id} className="card" data-testid={`source-row-${doc.doc_id}`}>
                                                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "start" }}>
                                                        <div style={{ flex: 1 }}>
                                                            <a
                                                                href={doc.canonical_url}
                                                                target="_blank"
                                                                rel="noopener noreferrer"
                                                                style={{ fontWeight: 500, fontSize: "var(--text-base)" }}
                                                            >
                                                                {doc.title}
                                                            </a>
                                                            {doc.snippet && (
                                                                <p style={{ fontSize: "var(--text-sm)", color: "var(--text-secondary)", marginTop: "var(--space-xs)", lineHeight: 1.5 }}>
                                                                    {doc.snippet.substring(0, 200)}{doc.snippet.length > 200 ? "…" : ""}
                                                                </p>
                                                            )}
                                                            <div style={{ display: "flex", gap: "var(--space-sm)", marginTop: "var(--space-sm)", fontSize: "var(--text-xs)", color: "var(--text-muted)" }}>
                                                                <span>{doc.source_name || "Unknown"}</span>
                                                                {doc.trust_tier && getTierBadge(doc.trust_tier)}
                                                                {doc.region && <span className="badge" style={{ background: "rgba(255,255,255,0.04)", fontSize: "0.65rem" }}>{doc.region}</span>}
                                                                <span>{formatDate(doc.published_at)}</span>
                                                            </div>
                                                        </div>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            )}

                            {activeTab === "claims" && (
                                <div className="animate-in">
                                    <div className="card">
                                        <h2 style={{ fontSize: "var(--text-lg)", fontWeight: 600, marginBottom: "var(--space-md)" }}>Claim Map</h2>
                                        <p style={{ color: "var(--text-muted)", fontStyle: "italic" }}>
                                            Claim extraction and conflict mapping will be available in Phase 2 when LLM extraction is enabled. This panel will show Known, Disputed, and Unknown claims with evidence references.
                                        </p>
                                    </div>
                                </div>
                            )}

                            {activeTab === "narrative" && (
                                <div className="animate-in">
                                    <div className="card">
                                        <h2 style={{ fontSize: "var(--text-lg)", fontWeight: 600, marginBottom: "var(--space-md)" }}>Narrative Framing</h2>
                                        <p style={{ color: "var(--text-muted)", fontStyle: "italic" }}>
                                            Local vs Global vs Official framing comparison will be available in Phase 2 when LLM synthesis is enabled.
                                        </p>
                                    </div>
                                </div>
                            )}

                            {activeTab === "comms" && (
                                <div className="animate-in">
                                    <div className="card">
                                        <h2 style={{ fontSize: "var(--text-lg)", fontWeight: 600, marginBottom: "var(--space-md)" }}>Comms Workbench</h2>
                                        <p style={{ color: "var(--text-muted)", fontStyle: "italic" }}>
                                            Comms recommendations, holding lines, and press Q&amp;A will be available in Phase 3.
                                        </p>
                                    </div>
                                </div>
                            )}

                            {activeTab === "timeline" && (
                                <div className="animate-in">
                                    <div className="card">
                                        <h2 style={{ fontSize: "var(--text-lg)", fontWeight: 600, marginBottom: "var(--space-md)" }}>Narrative Drift Timeline</h2>
                                        <p style={{ color: "var(--text-muted)", fontStyle: "italic" }}>
                                            Material change timeline tracking will be available in Phase 2.
                                        </p>
                                    </div>
                                </div>
                            )}
                        </>
                    )}
                </div>
            </div>
        </div>
    );
}
