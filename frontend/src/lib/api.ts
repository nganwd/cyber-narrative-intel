/**
 * API client for CYBERNARRATIVE backend.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface Source {
    source_id: string;
    name: string;
    domain: string;
    trust_tier: string;
    region: string;
    source_type: string;
    feed_type: string;
    feed_url: string | null;
    is_active: boolean;
    poll_interval_seconds: number;
    last_polled_at: string | null;
}

export interface DocumentBrief {
    doc_id: string;
    title: string;
    canonical_url: string;
    snippet: string | null;
    published_at: string | null;
    source_name: string | null;
    trust_tier: string | null;
    region: string | null;
}

export interface Incident {
    incident_id: string;
    title: string;
    status: string;
    created_at: string;
    last_material_change_at: string;
    local_relevance_score: number;
    strategic_relevance_score: number;
    urgency_score: number;
    confidence_score: number;
    ambiguity_risk_score: number;
    doc_count: number;
    entities_json: Record<string, unknown> | null;
    summary_json: Record<string, unknown> | null;
}

export interface IncidentDetail extends Incident {
    documents: DocumentBrief[];
}

export interface PaginatedResponse<T> {
    data: T[];
    page: number;
    limit: number;
    total: number;
}

export interface IngestionResult {
    status: string;
    message: string;
    items_fetched: number;
}

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
    const res = await fetch(`${API_BASE}${path}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options?.headers,
        },
    });

    if (!res.ok) {
        const errorBody = await res.text();
        throw new Error(`API error ${res.status}: ${errorBody}`);
    }

    return res.json();
}

// ── Incidents ────────────────────────────────────────────

export function fetchIncidents(params?: {
    page?: number;
    limit?: number;
    status?: string;
    sort?: string;
}): Promise<PaginatedResponse<Incident>> {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set("page", String(params.page));
    if (params?.limit) searchParams.set("limit", String(params.limit));
    if (params?.status) searchParams.set("status", String(params.status));
    if (params?.sort) searchParams.set("sort", params.sort);

    const qs = searchParams.toString();
    return apiFetch(`/api/v1/incidents/${qs ? `?${qs}` : ""}`);
}

export function fetchIncident(id: string): Promise<IncidentDetail> {
    return apiFetch(`/api/v1/incidents/${id}`);
}

// ── Documents ────────────────────────────────────────────

export function fetchDocuments(params?: {
    page?: number;
    limit?: number;
    search?: string;
}): Promise<PaginatedResponse<DocumentBrief>> {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set("page", String(params.page));
    if (params?.limit) searchParams.set("limit", String(params.limit));
    if (params?.search) searchParams.set("search", params.search);

    const qs = searchParams.toString();
    return apiFetch(`/api/v1/documents/${qs ? `?${qs}` : ""}`);
}

export function fetchDocumentsByIncident(
    incidentId: string,
    params?: { page?: number; limit?: number }
): Promise<PaginatedResponse<DocumentBrief>> {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set("page", String(params.page));
    if (params?.limit) searchParams.set("limit", String(params.limit));

    const qs = searchParams.toString();
    return apiFetch(`/api/v1/documents/by-incident/${incidentId}${qs ? `?${qs}` : ""}`);
}

// ── Sources ──────────────────────────────────────────────

export function fetchSources(): Promise<Source[]> {
    return apiFetch("/api/v1/sources/");
}

// ── Ingestion ────────────────────────────────────────────

export function triggerIngestion(type: "rss" | "gdelt" | "all"): Promise<IngestionResult> {
    return apiFetch(`/api/v1/ingestion/${type}`, { method: "POST" });
}
