-- ═══════════════════════════════════════════════════════════════════════════
-- Colony.OS — Row Level Security Policies
-- Run this AFTER prisma migrate dev
-- ═══════════════════════════════════════════════════════════════════════════

-- Enable RLS on all tenant-scoped tables
ALTER TABLE runs              ENABLE ROW LEVEL SECURITY;
ALTER TABLE run_events        ENABLE ROW LEVEL SECURITY;
ALTER TABLE action_auth_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE crm_contacts      ENABLE ROW LEVEL SECURITY;
ALTER TABLE crm_deals         ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_memories    ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_configs     ENABLE ROW LEVEL SECURITY;
ALTER TABLE integration_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE subscriptions     ENABLE ROW LEVEL SECURITY;

-- Force RLS even for table owners (defence in depth)
ALTER TABLE runs              FORCE ROW LEVEL SECURITY;
ALTER TABLE run_events        FORCE ROW LEVEL SECURITY;
ALTER TABLE action_auth_requests FORCE ROW LEVEL SECURITY;
ALTER TABLE crm_contacts      FORCE ROW LEVEL SECURITY;
ALTER TABLE crm_deals         FORCE ROW LEVEL SECURITY;
ALTER TABLE agent_memories    FORCE ROW LEVEL SECURITY;
ALTER TABLE agent_configs     FORCE ROW LEVEL SECURITY;
ALTER TABLE integration_tokens FORCE ROW LEVEL SECURITY;
ALTER TABLE subscriptions     FORCE ROW LEVEL SECURITY;

-- ── Isolation policies (read + write) ───────────────────────────────────────
-- FastAPI sets: SET LOCAL app.current_tenant_id = '<tenant_id>';
-- before every query in the session.

CREATE POLICY runs_tenant_isolation ON runs
  USING (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT)
  WITH CHECK (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT);

CREATE POLICY run_events_tenant_isolation ON run_events
  USING (run_id IN (
    SELECT id FROM runs
    WHERE tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT
  ));

CREATE POLICY auth_requests_tenant_isolation ON action_auth_requests
  USING (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT)
  WITH CHECK (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT);

CREATE POLICY crm_contacts_tenant_isolation ON crm_contacts
  USING (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT)
  WITH CHECK (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT);

CREATE POLICY crm_deals_tenant_isolation ON crm_deals
  USING (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT)
  WITH CHECK (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT);

CREATE POLICY agent_memories_tenant_isolation ON agent_memories
  USING (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT)
  WITH CHECK (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT);

CREATE POLICY agent_configs_tenant_isolation ON agent_configs
  USING (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT)
  WITH CHECK (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT);

CREATE POLICY integration_tokens_tenant_isolation ON integration_tokens
  USING (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT)
  WITH CHECK (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT);

CREATE POLICY subscriptions_tenant_isolation ON subscriptions
  USING (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT)
  WITH CHECK (tenant_id = current_setting('app.current_tenant_id', TRUE)::TEXT);

-- ── pgvector index on agent_memories ────────────────────────────────────────
-- Add embedding column (not in Prisma schema — managed here)
ALTER TABLE agent_memories
  ADD COLUMN IF NOT EXISTS embedding vector(1536);

CREATE INDEX IF NOT EXISTS agent_memories_embedding_idx
  ON agent_memories USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 100);

-- ── Verification ────────────────────────────────────────────────────────────
DO $$
BEGIN
  RAISE NOTICE 'Colony.OS RLS policies applied successfully.';
END $$;
