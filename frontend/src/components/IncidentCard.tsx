import Link from "next/link";
import type { Incident } from "@/lib/api";

function getScoreClass(value: number): string {
    if (value >= 0.7) return "high";
    if (value >= 0.4) return "medium";
    return "low";
}

function getStatusBadgeClass(status: string): string {
    return `badge badge-${status}`;
}

function formatDate(dateStr: string): string {
    const d = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - d.getTime();
    const diffMin = Math.floor(diffMs / 60000);

    if (diffMin < 1) return "just now";
    if (diffMin < 60) return `${diffMin}m ago`;
    const diffHr = Math.floor(diffMin / 60);
    if (diffHr < 24) return `${diffHr}h ago`;
    const diffDays = Math.floor(diffHr / 24);
    return `${diffDays}d ago`;
}

interface IncidentCardProps {
    incident: Incident;
    index: number;
}

export default function IncidentCard({ incident, index }: IncidentCardProps) {
    return (
        <Link
            href={`/incidents/${incident.incident_id}`}
            style={{ textDecoration: "none", color: "inherit" }}
        >
            <div
                className={`card clickable animate-in stagger-${Math.min(index + 1, 5)}`}
                data-testid={`incident-card-${incident.incident_id}`}
                style={{ opacity: 0 }}
            >
                <div className="incident-card">
                    <div>
                        <div className="card-header">
                            <span className={getStatusBadgeClass(incident.status)}>
                                {incident.status}
                            </span>
                        </div>
                        <div className="card-title">{incident.title}</div>

                        <div className="score-group" style={{ marginTop: "var(--space-sm)" }}>
                            <div className={`score-pill ${getScoreClass(incident.local_relevance_score)}`}>
                                <span className="score-label">LR</span>
                                <span className="score-value">
                                    {(incident.local_relevance_score * 100).toFixed(0)}
                                </span>
                            </div>
                            <div className={`score-pill ${getScoreClass(incident.urgency_score)}`}>
                                <span className="score-label">URG</span>
                                <span className="score-value">
                                    {(incident.urgency_score * 100).toFixed(0)}
                                </span>
                            </div>
                            <div className={`score-pill ${getScoreClass(incident.confidence_score)}`}>
                                <span className="score-label">CONF</span>
                                <span className="score-value">
                                    {(incident.confidence_score * 100).toFixed(0)}
                                </span>
                            </div>
                            <div className={`score-pill ${getScoreClass(incident.ambiguity_risk_score)}`}>
                                <span className="score-label">AMB</span>
                                <span className="score-value">
                                    {(incident.ambiguity_risk_score * 100).toFixed(0)}
                                </span>
                            </div>
                        </div>

                        <div className="card-meta">
                            <span className="source-count">
                                📄 {incident.doc_count} sources
                            </span>
                            <span>·</span>
                            <span>Updated {formatDate(incident.last_material_change_at)}</span>
                        </div>
                    </div>
                </div>
            </div>
        </Link>
    );
}
