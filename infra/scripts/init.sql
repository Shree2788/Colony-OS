-- Colony.OS Database Initialization
-- Runs once on first container startup

-- Enable pgvector for Agent Memory embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable pg_trgm for fuzzy CRM search
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Confirm extensions
DO $$
BEGIN
  RAISE NOTICE 'Colony.OS DB initialized: pgvector, uuid-ossp, pg_trgm ready.';
END $$;
