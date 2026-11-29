-- =============================================================================
-- Migration: V022_ai_chat_sessions_messages.sql
-- Description: Creates ai.chat_sessions and ai.chat_messages for RAG clinical
--              chatbot interactions, citations, confidence & escalation (4.4)
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

-- 1. Create ai.chat_sessions
CREATE TABLE IF NOT EXISTS ai.chat_sessions (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
    patient_id UUID REFERENCES clinical.patients(id) ON DELETE SET NULL,
    session_title VARCHAR(255) NOT NULL DEFAULT 'Clinical Assistant Session',
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    context JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_chat_session_status 
        CHECK (status IN ('active', 'closed', 'handed_off'))
);

-- Trigger for updated_at on ai.chat_sessions
DROP TRIGGER IF EXISTS trg_ai_chat_sessions_updated_at ON ai.chat_sessions;
CREATE TRIGGER trg_ai_chat_sessions_updated_at
    BEFORE UPDATE ON ai.chat_sessions
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- 2. Create ai.chat_messages
CREATE TABLE IF NOT EXISTS ai.chat_messages (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    session_id UUID NOT NULL REFERENCES ai.chat_sessions(id) ON DELETE CASCADE,
    sender_role VARCHAR(30) NOT NULL,
    message_text TEXT NOT NULL,
    cited_sources JSONB DEFAULT '[]'::jsonb,
    confidence NUMERIC(5, 4),
    handed_off BOOLEAN NOT NULL DEFAULT FALSE,
    handed_off_to UUID REFERENCES hospital.doctors(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_chat_message_role 
        CHECK (sender_role IN ('user', 'assistant', 'system', 'clinician')),
    CONSTRAINT chk_chat_message_confidence 
        CHECK (confidence IS NULL OR (confidence >= 0.0 AND confidence <= 1.0))
);

COMMIT;
