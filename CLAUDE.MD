# CYBERNARRATIVE — Project Context

## What This Is

An auditable **Cyber Incident Narrative Intelligence & Comms Decision-Support Platform** for a comms department (Singapore context). It aggregates cybersecurity news from local and global sources, clusters articles into incidents, and will eventually use LLMs to extract claims, synthesize briefs, and generate comms recommendations.

## Architecture

- **Backend**: Python FastAPI (async) + SQLAlchemy + SQLite (dev) / PostgreSQL + pgvector (prod)
- **Frontend**: Next.js 15, TypeScript, App Router, vanilla CSS (dark mode design system)
- **Ingestion**: RSS feeds + GDELT API (free) — extensible to web scrapers, email, file upload
- **LLM strategy** (Phase 2+): GPT-4o primary, Claude fallback, local option; all outputs must be auditable

## Project Structure

```
├── docker-compose.yml          # PG + Redis (production)
├── backend/
│   ├── .env                    # SQLite config for local dev
│   ├── venv/                   # Python virtual environment
│   └── app/
│       ├── main.py             # FastAPI entry point (lifespan: DB init + seed)
│       ├── config.py           # Pydantic settings (dual SQLite/PG mode)
│       ├── database.py         # Async SQLAlchemy (auto-detects SQLite vs PG)
│       ├── schemas.py          # Pydantic request/response schemas
│       ├── models/             # SQLAlchemy models (6 entities)
│       │   ├── source.py       # SourceRegistry
│       │   ├── document.py     # NormalizedDocument
│       │   ├── incident.py     # IncidentCluster
│       │   ├── claim.py        # ClaimLedger, Claim, EvidenceRef
│       │   └── audit.py        # AuditEvent
│       ├── routers/            # API endpoints
│       │   ├── incidents.py    # CRUD + paginated listing + filtering
│       │   ├── documents.py    # Search + listing
│       │   ├── sources.py      # Source registry management
│       │   └── ingestion.py    # Trigger RSS/GDELT/all ingestion
│       └── services/
│           ├── seed_data.py    # 14 curated sources (6 local SG)
│           └── ingestion/
│               ├── rss_connector.py    # Async RSS feed parser
│               └── gdelt_connector.py  # GDELT DOC API connector
└── frontend/
    ├── .env.local              # Points to localhost:8000
    └── src/
        ├── app/
        │   ├── globals.css             # Full design system (40+ CSS tokens)
        │   ├── layout.tsx              # Root layout
        │   ├── page.tsx                # Redirects to /dashboard
        │   ├── dashboard/page.tsx      # Incident queue + ingestion trigger
        │   └── incidents/[id]/page.tsx # 6-tab incident detail
        ├── components/
        │   ├── Sidebar.tsx
        │   ├── TopBar.tsx
        │   └── IncidentCard.tsx
        └── lib/
            └── api.ts          # Type-safe fetch wrappers
```

## Key Design Decisions

1. **Decision unit = Incident Cluster**, not individual articles
2. **Local-first relevance** — Singapore context is primary; global is secondary
3. **Preserve disagreement** — conflicting claims are comms risk signals, not errors
4. **Auditable LLM outputs** — every output must show: why, what it used, what's uncertain
5. **60% editorial judgment / 40% speed** — optimize for ambiguity-handling
6. **Source exclusion as first-class control** — users shape what the LLM sees

## Data Sources (14 registered, 15 with GDELT)

**Local SG (T1):** CNA, Straits Times*, Mothership, Zaobao*, TODAY, CSA*
**Global T1:** The Hacker News, BleepingComputer, Krebs, Dark Reading, SecurityWeek
**Official:** CISA Advisories
**Vendor (T2):** Recorded Future, Mandiant
**Aggregator:** GDELT (auto-registered)

*\* = No RSS feed; needs crawler or manual input*

## Running Locally

```bash
# Backend (no Docker needed — uses SQLite)
cd backend
.\venv\Scripts\activate        # Windows
uvicorn app.main:app --reload --port 8000
# API docs: http://localhost:8000/docs

# Frontend
cd frontend
npm run dev
# Dashboard: http://localhost:3000
```

## Development Phases

| Phase | Scope | Status |
|-------|-------|--------|
| **Phase 1 (MVP)** | Ingest → Normalize → Cluster → Basic Dashboard | 🟡 In progress (ingestion done, clustering next) |
| **Phase 2 (Intel)** | LLM extraction → Claim ledger → Narrative framing | Not started |
| **Phase 3 (Comms)** | LLM synthesis → Recommendations → Approval workflow | Not started |
| **Phase 4 (Learning)** | Feedback loops → Prompt tuning → Source trust refinement | Not started |

## Blueprint Documents

Full technical specification is in `.gemini/antigravity/brain/2ba2bb51-8db4-4964-891b-c92d25b50904/`:
- `blueprint_00_index.md` — Master index
- `blueprint_01` through `blueprint_09` — IA, user journeys, data architecture, API surface, components, page blueprints, tech stack, performance, SEO

## Conventions

- **Backend**: Async everywhere (asyncpg/aiosqlite). Models use string IDs (`str` with `uuid4()` default) for SQLite compatibility. JSON stored as `Text` columns.
- **Frontend**: Vanilla CSS with CSS custom properties (no Tailwind). Design tokens defined in `globals.css`. All interactive elements have `data-testid` attributes.
- **API**: RESTful, versioned (`/api/v1/`). Pagination via `page` + `limit` query params. Sorting via `sort` param (prefix `-` for descending).
