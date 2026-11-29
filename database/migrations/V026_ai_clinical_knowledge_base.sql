-- =============================================================================
-- Migration: V026_ai_clinical_knowledge_base.sql
-- Description: Creates ai.clinical_knowledge_base for MedQuAD medical Q&A corpus
--              supporting RAG clinical chatbot queries and full-text search
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS ai.clinical_knowledge_base (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    document_id VARCHAR(50) NOT NULL,
    source VARCHAR(100) NOT NULL,
    source_url VARCHAR(1024),
    focus VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    synonyms JSONB DEFAULT '[]'::jsonb,
    question_id VARCHAR(100) NOT NULL,
    question_type VARCHAR(100) NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    tsv TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(focus, '') || ' ' || coalesce(question, '') || ' ' || coalesce(answer, ''))
    ) STORED,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Full-text GIN index for RAG similarity / keyword searching
CREATE INDEX IF NOT EXISTS idx_clinical_knowledge_tsv 
    ON ai.clinical_knowledge_base USING GIN(tsv);

-- B-tree indexes for fast filtered lookups
CREATE INDEX IF NOT EXISTS idx_clinical_knowledge_focus 
    ON ai.clinical_knowledge_base (focus);

CREATE INDEX IF NOT EXISTS idx_clinical_knowledge_source 
    ON ai.clinical_knowledge_base (source);

CREATE INDEX IF NOT EXISTS idx_clinical_knowledge_qtype 
    ON ai.clinical_knowledge_base (question_type);

COMMIT;
