#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════
# Colony.OS — Local Development Startup Script
# Starts: PostgreSQL, Redis, FastAPI, Celery Worker, Next.js
# ═══════════════════════════════════════════════════════════════════

set -e

COLONY_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
GREEN="\033[0;32m"
AMBER="\033[0;33m"
BLUE="\033[0;34m"
RESET="\033[0m"

echo ""
echo "  🏛️  Colony.OS — Starting Local Dev Environment"
echo "  ─────────────────────────────────────────────"
echo ""

# ── 1. Check Docker ──────────────────────────────────────────────
if ! command -v docker &> /dev/null; then
  echo "  ⚠️  Docker not found. Please install Docker Desktop."
  echo "     https://www.docker.com/products/docker-desktop/"
  exit 1
fi

# ── 2. Ensure .env exists ────────────────────────────────────────
if [ ! -f "$COLONY_ROOT/.env" ]; then
  echo -e "  ${AMBER}⚠️  .env not found — copying from .env.example${RESET}"
  cp "$COLONY_ROOT/.env.example" "$COLONY_ROOT/.env"
  echo -e "  ${AMBER}   Edit $COLONY_ROOT/.env with your API keys before continuing.${RESET}"
fi

# Sync .env to apps
cp "$COLONY_ROOT/.env" "$COLONY_ROOT/apps/web/.env.local"
cp "$COLONY_ROOT/.env" "$COLONY_ROOT/apps/api/.env"

# ── 3. Start Docker services ─────────────────────────────────────
echo -e "  ${BLUE}▶ Starting PostgreSQL (pgvector) + Redis...${RESET}"
docker-compose -f "$COLONY_ROOT/docker-compose.yml" up -d db redis

echo "  ⏳ Waiting for PostgreSQL to be ready..."
until docker exec colony-db pg_isready -U colony -d colony_os &> /dev/null; do
  sleep 1
done
echo -e "  ${GREEN}✅ PostgreSQL ready${RESET}"

until docker exec colony-redis redis-cli ping &> /dev/null; do
  sleep 1
done
echo -e "  ${GREEN}✅ Redis ready${RESET}"

# ── 4. Run Prisma migrations ─────────────────────────────────────
echo -e "\n  ${BLUE}▶ Running Prisma migrations...${RESET}"
cd "$COLONY_ROOT"

# Load .env into current shell for all subsequent commands
export $(grep -v '^#' .env | xargs)

pnpm --filter @colony/prisma migrate:dev --name init 2>/dev/null || true

# Apply RLS policies
PGPASSWORD=colony psql -h localhost -U colony -d colony_os \
  -f "$COLONY_ROOT/infra/scripts/rls.sql" 2>/dev/null || \
  echo -e "  ${AMBER}   Note: Apply rls.sql manually after first migration${RESET}"

echo -e "  ${GREEN}✅ Database ready${RESET}"

# ── 5. Start FastAPI (background) ────────────────────────────────
echo -e "\n  ${BLUE}▶ Starting FastAPI on :8000...${RESET}"
cd "$COLONY_ROOT/apps/api"
source "$HOME/.local/bin/env" 2>/dev/null || true
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
API_PID=$!
echo -e "  ${GREEN}✅ API started (PID: $API_PID)${RESET}"

# ── 6. Start Celery Worker (background) ──────────────────────────
echo -e "\n  ${BLUE}▶ Starting Celery worker...${RESET}"
cd "$COLONY_ROOT/apps/api"
uv run celery -A core.celery_app worker --loglevel=info --concurrency=2 &
CELERY_PID=$!
echo -e "  ${GREEN}✅ Celery started (PID: $CELERY_PID)${RESET}"

# ── 7. Start Next.js ─────────────────────────────────────────────
echo -e "\n  ${BLUE}▶ Starting Next.js War Room on :3000...${RESET}"
cd "$COLONY_ROOT"
pnpm --filter @colony/web dev &
WEB_PID=$!

echo ""
echo "  ─────────────────────────────────────────────"
echo -e "  ${GREEN}🚀 Colony.OS is running!${RESET}"
echo ""
echo "  War Room:  http://localhost:3000/command"
echo "  API Docs:  http://localhost:8000/docs"
echo "  Health:    http://localhost:8000/health"
echo ""
echo "  Press Ctrl+C to stop all services."
echo "  ─────────────────────────────────────────────"
echo ""

# ── Cleanup on exit ──────────────────────────────────────────────
trap "echo ''; echo '  🛑 Stopping Colony.OS...'; kill $API_PID $CELERY_PID $WEB_PID 2>/dev/null; docker-compose -f '$COLONY_ROOT/docker-compose.yml' stop db redis; echo '  ✅ Done.'" EXIT

wait
