-- Initialize database schema for recommendation engine

CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(100) PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_cold_start BOOLEAN DEFAULT TRUE,
    interaction_count INTEGER DEFAULT 0,
    segment VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS items (
    item_id VARCHAR(100) PRIMARY KEY,
    item_name VARCHAR(255),
    category VARCHAR(100),
    provider_id VARCHAR(100),
    popularity_score FLOAT DEFAULT 0.5,
    trending_score FLOAT DEFAULT 0.5,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS interactions (
    interaction_id SERIAL PRIMARY KEY,
    user_id VARCHAR(100) NOT NULL,
    item_id VARCHAR(100) NOT NULL,
    session_id VARCHAR(100),
    interaction_type VARCHAR(50), -- 'click', 'view', 'purchase', 'rating'
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    value FLOAT,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE TABLE IF NOT EXISTS experiments (
    experiment_id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(255),
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    control_variant VARCHAR(50),
    treatment_variant VARCHAR(50),
    traffic_split FLOAT,
    primary_metric VARCHAR(100),
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS experiment_metrics (
    metric_id SERIAL PRIMARY KEY,
    experiment_id VARCHAR(100) NOT NULL,
    user_id VARCHAR(100),
    variant VARCHAR(50),
    metric_name VARCHAR(100),
    metric_value FLOAT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id)
);

CREATE TABLE IF NOT EXISTS recommendations (
    recommendation_id SERIAL PRIMARY KEY,
    request_id VARCHAR(200) UNIQUE,
    user_id VARCHAR(100),
    item_id VARCHAR(100),
    rank INTEGER,
    score FLOAT,
    experiment_variant VARCHAR(50),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE TABLE IF NOT EXISTS fairness_audits (
    audit_id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    check_name VARCHAR(100),
    check_status VARCHAR(50),
    details JSONB
);

CREATE TABLE IF NOT EXISTS model_performance (
    performance_id SERIAL PRIMARY KEY,
    model_name VARCHAR(100),
    metric_name VARCHAR(100),
    metric_value FLOAT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance

CREATE INDEX idx_user_id ON users(user_id);
CREATE INDEX idx_item_id ON items(item_id);
CREATE INDEX idx_interaction_user_item ON interactions(user_id, item_id);
CREATE INDEX idx_interaction_timestamp ON interactions(timestamp);
CREATE INDEX idx_experiment_metrics_experiment_id ON experiment_metrics(experiment_id);
CREATE INDEX idx_experiment_metrics_user_id ON experiment_metrics(user_id);
CREATE INDEX idx_recommendations_request_id ON recommendations(request_id);
CREATE INDEX idx_recommendations_user_id ON recommendations(user_id);
CREATE INDEX idx_recommendations_timestamp ON recommendations(timestamp);

-- Materialized view for recent interactions (for analytics)

CREATE VIEW recent_interactions AS
SELECT 
    user_id,
    COUNT(*) as interaction_count,
    COUNT(CASE WHEN interaction_type = 'purchase' THEN 1 END) as purchase_count,
    COUNT(CASE WHEN interaction_type = 'click' THEN 1 END) as click_count,
    AVG(value) as avg_value,
    MAX(timestamp) as last_interaction
FROM interactions
WHERE timestamp > NOW() - INTERVAL '30 days'
GROUP BY user_id;

-- Insert sample items for testing

INSERT INTO items (item_id, item_name, category, provider_id, popularity_score, trending_score) 
VALUES 
    ('item_00001', 'Wireless Headphones', 'electronics', 'provider_001', 0.9, 0.85),
    ('item_00002', 'Running Shoes', 'sports', 'provider_002', 0.8, 0.75),
    ('item_00003', 'Cooking Book', 'books', 'provider_003', 0.7, 0.6),
    ('item_00004', 'Desk Lamp', 'home', 'provider_001', 0.75, 0.7),
    ('item_00005', 'Cotton T-Shirt', 'clothing', 'provider_002', 0.6, 0.55),
    ('item_00006', 'Machine Learning 101', 'books', 'provider_003', 0.95, 0.9),
    ('item_00007', 'Smart Watch', 'electronics', 'provider_001', 0.88, 0.92),
    ('item_00008', 'Yoga Mat', 'sports', 'provider_002', 0.65, 0.7),
    ('item_00009', 'Desk Chair', 'home', 'provider_001', 0.72, 0.68),
    ('item_00010', 'Winter Jacket', 'clothing', 'provider_002', 0.78, 0.8)
ON CONFLICT (item_id) DO NOTHING;

-- Sample users

INSERT INTO users (user_id, is_cold_start, interaction_count)
VALUES 
    ('user_00001', FALSE, 150),
    ('user_00002', FALSE, 89),
    ('user_00003', FALSE, 234),
    ('user_00004', TRUE, 0),
    ('user_00005', TRUE, 1)
ON CONFLICT (user_id) DO NOTHING;

COMMIT;
