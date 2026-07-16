# Colony.OS

> **Multi-Agent Business Operating System** — CEO Orchestrator + Worker Agents + Private Vault CRM

---

## 🧠 Brain Stack

| Tier | Model | Role | Cost |
|---|---|---|---|
| CEO | `claude-opus-4-6` | Hierarchical planning & delegation | $15/1M |
| Worker | `claude-sonnet-4-6` | Execution, Computer Use, coding | $3/1M |
| Router | `gemini-3.1-flash-lite` | Task triage & JSON formatting | $0.25/1M |
| Memory | `gemini-3.1-flash-lite` | CRM context caching & recall | $0.25/1M |

---

## 🚀 Quick Start

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- Node.js ≥ 20 (`nvm` recommended)
- `pnpm` (`npm install -g pnpm`)
- `uv` Python package manager (auto-installed by dev script)

### 1. Clone & Configure
```bash
git clone <repo>
cd colony-os
cp .env.example .env
# Edit .env with your API keys (Anthropic, Google AI, Clerk, Razorpay)
```

### 2. Install dependencies
```bash
pnpm install
```

### 3. Install Python dependencies
```bash
cd apps/api
~/.local/bin/uv sync
```

### 4. Start everything
```bash
bash infra/scripts/dev.sh
```

This starts:
- PostgreSQL (pgvector) on `:5432`
- Redis on `:6379`  
- FastAPI + Celery on `:8000`
- Next.js War Room on `:3000`

---

## 🗺️ Project Structure

```
colony-os/
├── apps/
│   ├── web/          # Next.js 15 — War Room Dashboard
│   └── api/          # FastAPI — Orchestrator + REST/WebSocket
├── packages/
│   └── prisma/       # Prisma schema + migrations
├── infra/
│   ├── docker/       # Dockerfiles
│   └── scripts/      # dev.sh, init.sql, rls.sql
├── docker-compose.yml
└── .env.example
```

---

## 🔑 Required Environment Variables

```env
# Clerk (Auth)
CLERK_SECRET_KEY=sk_live_...
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_live_...

# AI Models  
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_AI_API_KEY=AIza...

# Razorpay (Billing)
RAZORPAY_KEY_ID=rzp_live_...
RAZORPAY_KEY_SECRET=...
```

---

## 🏛️ Architecture

```
Browser → Next.js War Room → FastAPI → LangGraph CEO Graph
                                           ├── Flash-Lite Router
                                           ├── Opus CEO Orchestrator  
                                           ├── Sonnet Workers (Docker)
                                           └── Memory (Gemini + pgvector)
```

---

## 📋 MVP Phases

- [x] **Phase 1**: Monorepo scaffold, Auth, DB, War Room shell
- [ ] **Phase 2**: Brain stack integration, WebSocket streaming, CRM
- [ ] **Phase 3**: Docker sandboxing, MCP integrations, Billing
- [ ] **Phase 4**: Production hardening, Fly.io deployment
