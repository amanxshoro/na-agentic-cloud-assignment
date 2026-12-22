-- ============================================================================
-- Agentic AI System – PostgreSQL schema (Task 5: Database & Storage Integration)
-- Applied by database/init_db.sh as the superuser, BEFORE the limited
-- application role receives its grants.
-- ============================================================================

\c agentic_ai_db

-- ---------------------------------------------------------------------------
-- Every user instruction received by the agent
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS agent_requests (
    id              BIGSERIAL PRIMARY KEY,
    session_id      VARCHAR(64)  NOT NULL,
    instruction     TEXT         NOT NULL,
    status          VARCHAR(24)  NOT NULL DEFAULT 'running',
    final_response  TEXT         NOT NULL DEFAULT '',
    llm_used        BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- Agent execution history: one row per tool call (step-by-step trace)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS agent_executions (
    id          BIGSERIAL PRIMARY KEY,
    request_id  BIGINT      NOT NULL REFERENCES agent_requests(id) ON DELETE CASCADE,
    step_no     INT         NOT NULL,
    tool_name   VARCHAR(64) NOT NULL,
    tool_args   JSONB       NOT NULL DEFAULT '{}'::jsonb,
    tool_result TEXT        NOT NULL DEFAULT '',
    status      VARCHAR(16) NOT NULL DEFAULT 'ok',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- Task results produced by successful tool executions
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS task_results (
    id          BIGSERIAL PRIMARY KEY,
    request_id  BIGINT      NOT NULL REFERENCES agent_requests(id) ON DELETE CASCADE,
    task_label  VARCHAR(128) NOT NULL,
    result      TEXT        NOT NULL DEFAULT '',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- Notes stored / recalled by the save_note & read_note agent tools
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notes (
    note_key    VARCHAR(64) PRIMARY KEY,
    content     TEXT        NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_exec_request ON agent_executions(request_id);
CREATE INDEX IF NOT EXISTS idx_requests_created ON agent_requests(created_at DESC);
