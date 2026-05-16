-- Appendix B — Database Schema
-- PostgreSQL schema for the AI-augmented product platform

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ─── Products ─────────────────────────────────────────────────────────────────
CREATE TABLE products (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            VARCHAR(200) NOT NULL,
    category        VARCHAR(100) NOT NULL,
    price           NUMERIC(12, 2) NOT NULL CHECK (price >= 0),
    attributes      JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_products_category ON products (category);
CREATE INDEX idx_products_attributes ON products USING GIN (attributes);

-- ─── AI Generated Descriptions ────────────────────────────────────────────────
CREATE TABLE ai_generated_descriptions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id      UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    user_id         VARCHAR(200) NOT NULL,
    description     TEXT NOT NULL,
    quality_score   FLOAT NOT NULL CHECK (quality_score BETWEEN 0 AND 1),
    model           VARCHAR(100) NOT NULL DEFAULT 'gpt-4o',
    prompt_tokens   INT,
    completion_tokens INT,
    cost_usd        NUMERIC(10, 6),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_descriptions_product ON ai_generated_descriptions (product_id);
CREATE INDEX idx_descriptions_quality ON ai_generated_descriptions (quality_score DESC);

-- ─── AI Skill Audit Log ───────────────────────────────────────────────────────
CREATE TABLE ai_skill_audit (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    skill_name      VARCHAR(100) NOT NULL,
    user_id         VARCHAR(200),
    input_hash      CHAR(64) NOT NULL,    -- SHA-256 of input for dedup
    success         BOOLEAN NOT NULL,
    latency_ms      INT,
    error_message   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_skill ON ai_skill_audit (skill_name, created_at DESC);
CREATE INDEX idx_audit_user  ON ai_skill_audit (user_id, created_at DESC);
