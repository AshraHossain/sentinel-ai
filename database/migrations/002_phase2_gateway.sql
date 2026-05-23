-- Phase 2: Gateway Database Migrations
-- Created: 2026-05-22
-- Adds: Rate limit tracking, session enhancements, cost accounting

-- ============================================================================
-- Rate Limits Table
-- ============================================================================
CREATE TABLE rate_limits (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    strategy VARCHAR(50) NOT NULL,  -- REQUESTS_PER_MINUTE, TOKENS_PER_HOUR, COST_PER_DAY
    limit_value INTEGER NOT NULL,
    window_seconds INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_rate_limits_user_strategy ON rate_limits(user_id, strategy);
CREATE INDEX idx_rate_limits_created_at ON rate_limits(created_at DESC);

-- ============================================================================
-- Rate Limit Events (audit trail of limit violations)
-- ============================================================================
CREATE TABLE rate_limit_events (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    api_key VARCHAR(36) NOT NULL REFERENCES api_keys(id) ON DELETE CASCADE,
    strategy VARCHAR(50) NOT NULL,
    current_value INTEGER NOT NULL,
    limit_value INTEGER NOT NULL,
    triggered_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_rate_limit_events_user_id ON rate_limit_events(user_id);
CREATE INDEX idx_rate_limit_events_strategy ON rate_limit_events(strategy);
CREATE INDEX idx_rate_limit_events_triggered_at ON rate_limit_events(triggered_at DESC);

-- ============================================================================
-- Token Usage Table (detailed tracking)
-- ============================================================================
CREATE TABLE token_usage (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    api_key_id VARCHAR(36) NOT NULL REFERENCES api_keys(id) ON DELETE CASCADE,
    request_id VARCHAR(36),
    model VARCHAR(100) NOT NULL,
    prompt_tokens INTEGER NOT NULL,
    response_tokens INTEGER NOT NULL,
    total_tokens INTEGER NOT NULL,
    estimated_cost NUMERIC(10, 6),
    actual_cost NUMERIC(10, 6),
    usage_date DATE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_token_usage_user_id ON token_usage(user_id);
CREATE INDEX idx_token_usage_api_key_id ON token_usage(api_key_id);
CREATE INDEX idx_token_usage_model ON token_usage(model);
CREATE INDEX idx_token_usage_usage_date ON token_usage(usage_date DESC);
CREATE INDEX idx_token_usage_created_at ON token_usage(created_at DESC);

-- ============================================================================
-- Cost Tracking Table (aggregated by user/day)
-- ============================================================================
CREATE TABLE cost_tracking (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tracking_date DATE NOT NULL,
    tokens_used INTEGER DEFAULT 0,
    estimated_cost NUMERIC(10, 6) DEFAULT 0,
    actual_cost NUMERIC(10, 6) DEFAULT 0,
    requests_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_cost_tracking_user_date ON cost_tracking(user_id, tracking_date);
CREATE INDEX idx_cost_tracking_created_at ON cost_tracking(created_at DESC);

-- ============================================================================
-- Session Details Enhancement (extended from Phase 1)
-- ============================================================================
ALTER TABLE sessions
ADD COLUMN IF NOT EXISTS request_count INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS total_tokens INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS estimated_cost NUMERIC(10, 6) DEFAULT 0;

-- ============================================================================
-- Performance Metrics Table
-- ============================================================================
CREATE TABLE performance_metrics (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    period_seconds INTEGER NOT NULL,  -- 60, 300, 3600, 86400
    total_requests INTEGER DEFAULT 0,
    requests_allowed INTEGER DEFAULT 0,
    requests_blocked INTEGER DEFAULT 0,
    requests_flagged INTEGER DEFAULT 0,
    requests_errored INTEGER DEFAULT 0,
    avg_latency_ms NUMERIC(10, 2) DEFAULT 0,
    p50_latency_ms NUMERIC(10, 2) DEFAULT 0,
    p95_latency_ms NUMERIC(10, 2) DEFAULT 0,
    p99_latency_ms NUMERIC(10, 2) DEFAULT 0,
    min_latency_ms NUMERIC(10, 2) DEFAULT 0,
    max_latency_ms NUMERIC(10, 2) DEFAULT 0,
    total_tokens INTEGER DEFAULT 0,
    avg_tokens_per_request NUMERIC(10, 2) DEFAULT 0,
    total_cost NUMERIC(10, 6) DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_performance_metrics_timestamp ON performance_metrics(timestamp DESC);
CREATE INDEX idx_performance_metrics_period ON performance_metrics(period_seconds);

-- ============================================================================
-- Model Usage Statistics Table
-- ============================================================================
CREATE TABLE model_usage_stats (
    id SERIAL PRIMARY KEY,
    model VARCHAR(100) NOT NULL,
    date DATE NOT NULL,
    request_count INTEGER DEFAULT 0,
    total_tokens INTEGER DEFAULT 0,
    avg_latency_ms NUMERIC(10, 2) DEFAULT 0,
    errors INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_model_usage_stats_model_date ON model_usage_stats(model, date);
CREATE INDEX idx_model_usage_stats_created_at ON model_usage_stats(created_at DESC);

-- ============================================================================
-- Trigger: Update cost_tracking on token_usage insert
-- ============================================================================
CREATE OR REPLACE FUNCTION update_cost_tracking()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO cost_tracking (user_id, tracking_date, tokens_used, estimated_cost, requests_count)
    VALUES (NEW.user_id, NEW.usage_date, NEW.total_tokens, NEW.estimated_cost, 1)
    ON CONFLICT (user_id, tracking_date) DO UPDATE SET
        tokens_used = cost_tracking.tokens_used + NEW.total_tokens,
        estimated_cost = cost_tracking.estimated_cost + COALESCE(NEW.estimated_cost, 0),
        requests_count = cost_tracking.requests_count + 1,
        updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_cost_tracking
AFTER INSERT ON token_usage
FOR EACH ROW
EXECUTE FUNCTION update_cost_tracking();

-- ============================================================================
-- Trigger: Update model_usage_stats
-- ============================================================================
CREATE OR REPLACE FUNCTION update_model_usage_stats()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO model_usage_stats (model, date, request_count, total_tokens)
    VALUES (NEW.model, NEW.usage_date, 1, NEW.total_tokens)
    ON CONFLICT (model, date) DO UPDATE SET
        request_count = model_usage_stats.request_count + 1,
        total_tokens = model_usage_stats.total_tokens + NEW.total_tokens,
        updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_model_usage_stats
AFTER INSERT ON token_usage
FOR EACH ROW
EXECUTE FUNCTION update_model_usage_stats();

-- ============================================================================
-- Views for reporting
-- ============================================================================

-- Daily cost summary by user
CREATE OR REPLACE VIEW daily_cost_summary AS
SELECT
    user_id,
    tracking_date,
    tokens_used,
    estimated_cost,
    requests_count,
    ROUND(tokens_used::numeric / requests_count, 0) as avg_tokens_per_request
FROM cost_tracking
ORDER BY tracking_date DESC, user_id;

-- Model performance ranking
CREATE OR REPLACE VIEW model_performance_ranking AS
SELECT
    model,
    SUM(request_count) as total_requests,
    SUM(total_tokens) as total_tokens,
    ROUND(AVG(avg_latency_ms)::numeric, 2) as avg_latency_ms,
    SUM(errors) as total_errors,
    ROUND(100.0 * (SUM(errors)::numeric / SUM(request_count)), 2) as error_rate_percent
FROM model_usage_stats
GROUP BY model
ORDER BY total_requests DESC;

-- Top users by usage
CREATE OR REPLACE VIEW top_users_by_usage AS
SELECT
    user_id,
    SUM(tokens_used) as total_tokens,
    SUM(estimated_cost) as total_cost,
    SUM(requests_count) as total_requests,
    MAX(tracking_date) as last_usage_date
FROM cost_tracking
GROUP BY user_id
ORDER BY total_cost DESC
LIMIT 100;

-- ============================================================================
-- Comments
-- ============================================================================
COMMENT ON TABLE rate_limits IS 'Rate limit configuration per user';
COMMENT ON TABLE rate_limit_events IS 'Audit trail of rate limit violations';
COMMENT ON TABLE token_usage IS 'Detailed token usage tracking per request';
COMMENT ON TABLE cost_tracking IS 'Aggregated daily cost tracking per user';
COMMENT ON TABLE performance_metrics IS 'Aggregated system performance metrics';
COMMENT ON TABLE model_usage_stats IS 'Per-model usage statistics';

COMMENT ON COLUMN token_usage.estimated_cost IS 'Cost estimated before API call';
COMMENT ON COLUMN token_usage.actual_cost IS 'Cost reported by LLM provider after call';
COMMENT ON COLUMN cost_tracking.tracking_date IS 'UTC date for usage aggregation';
