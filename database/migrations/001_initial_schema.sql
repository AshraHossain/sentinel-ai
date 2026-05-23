-- SentinelAI Initial Database Schema
-- Phase 1 Foundation
-- Created: 2026-05-22

-- Enable UUID extension (PostgreSQL)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- Users Table
-- ============================================================================
CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_active_created ON users(active, created_at DESC);

-- ============================================================================
-- API Keys Table
-- ============================================================================
CREATE TABLE api_keys (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    key_hash VARCHAR(255) NOT NULL UNIQUE,
    key_prefix VARCHAR(20) NOT NULL,
    active BOOLEAN DEFAULT true,
    last_used_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_api_keys_user_id ON api_keys(user_id);
CREATE INDEX idx_api_keys_key_prefix ON api_keys(key_prefix);
CREATE INDEX idx_api_keys_active ON api_keys(active);
CREATE INDEX idx_api_keys_expires_at ON api_keys(expires_at);

-- ============================================================================
-- Sessions Table
-- ============================================================================
CREATE TABLE sessions (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_token VARCHAR(255) NOT NULL UNIQUE,
    ip_address VARCHAR(45),
    user_agent TEXT,
    active BOOLEAN DEFAULT true,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP WITH TIME ZONE,
    last_activity_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_sessions_user_id ON sessions(user_id);
CREATE INDEX idx_sessions_token ON sessions(session_token);
CREATE INDEX idx_sessions_active ON sessions(active);
CREATE INDEX idx_sessions_started_at ON sessions(started_at DESC);

-- ============================================================================
-- Requests Table (Phase 2+)
-- ============================================================================
CREATE TABLE requests (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id VARCHAR(36) NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    prompt TEXT NOT NULL,
    prompt_length INTEGER NOT NULL,
    tokens INTEGER NOT NULL,
    risk_score NUMERIC(4, 3),
    rule_score NUMERIC(4, 3),
    ml_score NUMERIC(4, 3),
    llm_score NUMERIC(4, 3),
    detection_details JSONB,
    status VARCHAR(20) DEFAULT 'allowed',
    reason TEXT,
    response_content TEXT,
    response_tokens INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_requests_user_id ON requests(user_id);
CREATE INDEX idx_requests_session_id ON requests(session_id);
CREATE INDEX idx_requests_status ON requests(status);
CREATE INDEX idx_requests_risk_score ON requests(risk_score DESC);
CREATE INDEX idx_requests_created_at ON requests(created_at DESC);
CREATE INDEX idx_requests_prompt_length ON requests(prompt_length);

-- ============================================================================
-- Audit Logs Table (Append-Only, No Deletes)
-- ============================================================================
CREATE TABLE audit_logs (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id VARCHAR(36),
    details JSONB NOT NULL,
    ip_address VARCHAR(45),
    status VARCHAR(20) DEFAULT 'success',
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- No UPDATE or DELETE permissions on audit_logs
CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_resource_type ON audit_logs(resource_type);
CREATE INDEX idx_audit_logs_resource_id ON audit_logs(resource_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_logs_status ON audit_logs(status);

-- ============================================================================
-- Metrics Table
-- ============================================================================
CREATE TABLE metrics (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    requests_total INTEGER DEFAULT 0,
    requests_allowed INTEGER DEFAULT 0,
    requests_blocked INTEGER DEFAULT 0,
    requests_flagged INTEGER DEFAULT 0,
    avg_latency_ms NUMERIC(10, 2) DEFAULT 0,
    p99_latency_ms NUMERIC(10, 2) DEFAULT 0,
    tokens_processed INTEGER DEFAULT 0,
    errors INTEGER DEFAULT 0
);

CREATE INDEX idx_metrics_timestamp ON metrics(timestamp DESC);

-- ============================================================================
-- Trigger: Update users.updated_at
-- ============================================================================
CREATE OR REPLACE FUNCTION update_user_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_users_updated_at
BEFORE UPDATE ON users
FOR EACH ROW
EXECUTE FUNCTION update_user_updated_at();

-- ============================================================================
-- Trigger: Update sessions.last_activity_at
-- ============================================================================
CREATE OR REPLACE FUNCTION update_session_activity()
RETURNS TRIGGER AS $$
BEGIN
    NEW.last_activity_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_sessions_activity
BEFORE UPDATE ON sessions
FOR EACH ROW
EXECUTE FUNCTION update_session_activity();

-- ============================================================================
-- View: User API Stats
-- ============================================================================
CREATE VIEW user_api_stats AS
SELECT
    u.id,
    u.email,
    COUNT(r.id) as total_requests,
    COUNT(CASE WHEN r.status = 'blocked' THEN 1 END) as blocked_requests,
    AVG(r.tokens) as avg_tokens,
    MAX(r.created_at) as last_request_at
FROM users u
LEFT JOIN requests r ON u.id = r.user_id
GROUP BY u.id, u.email;

-- ============================================================================
-- View: Recent Audit Events
-- ============================================================================
CREATE VIEW recent_audit_events AS
SELECT
    a.id,
    a.user_id,
    a.action,
    a.resource_type,
    a.details,
    a.created_at,
    u.email as user_email
FROM audit_logs a
LEFT JOIN users u ON a.user_id = u.id
ORDER BY a.created_at DESC
LIMIT 100;

-- ============================================================================
-- Comments (Documentation)
-- ============================================================================
COMMENT ON TABLE users IS 'SentinelAI user accounts';
COMMENT ON TABLE api_keys IS 'API keys for authentication (hashed for security)';
COMMENT ON TABLE sessions IS 'User session tracking';
COMMENT ON TABLE requests IS 'AI requests processed through gateway (Phase 2+)';
COMMENT ON TABLE audit_logs IS 'Immutable audit trail (append-only)';
COMMENT ON TABLE metrics IS 'System metrics for monitoring';

COMMENT ON COLUMN api_keys.key_hash IS 'Bcrypt hash of the API key (never store plain key)';
COMMENT ON COLUMN api_keys.key_prefix IS 'First 20 chars of key for efficient lookup';
COMMENT ON COLUMN requests.risk_score IS 'Composite risk score 0-1 (Phase 3+)';
COMMENT ON COLUMN audit_logs.id IS 'Immutable ID (append-only, no updates)';
