-- ============================================================
-- FACTS.  Grain documented on every table.  All FKs enforced.
-- ============================================================

-- Grain: one row per website session.
DROP TABLE IF EXISTS mart.fact_sessions CASCADE;
CREATE TABLE mart.fact_sessions (
    session_id          TEXT PRIMARY KEY,
    date_key            INTEGER NOT NULL REFERENCES mart.dim_date(date_key),
    customer_key        BIGINT      REFERENCES mart.dim_customer(customer_key), -- NULL = anonymous visitor
    channel_key         INTEGER NOT NULL REFERENCES mart.dim_channel(channel_key),
    campaign_key        BIGINT      REFERENCES mart.dim_campaign(campaign_key),
    device_key          INTEGER NOT NULL REFERENCES mart.dim_device(device_key),
    geography_key       INTEGER NOT NULL REFERENCES mart.dim_geography(geography_key),
    is_returning        BOOLEAN NOT NULL,
    session_start       TIMESTAMP NOT NULL,
    duration_seconds    INTEGER NOT NULL CHECK (duration_seconds >= 0),
    page_views          SMALLINT NOT NULL CHECK (page_views >= 1),
    viewed_product      BOOLEAN NOT NULL,
    added_to_cart       BOOLEAN NOT NULL,
    reached_checkout    BOOLEAN NOT NULL,
    converted           BOOLEAN NOT NULL
);
CREATE INDEX idx_fs_date ON mart.fact_sessions(date_key);
CREATE INDEX idx_fs_channel ON mart.fact_sessions(channel_key);
CREATE INDEX idx_fs_campaign ON mart.fact_sessions(campaign_key);
CREATE INDEX idx_fs_device ON mart.fact_sessions(device_key);

-- Grain: one row per customer interaction event within a session.
DROP TABLE IF EXISTS mart.fact_customer_events CASCADE;
CREATE TABLE mart.fact_customer_events (
    event_id            BIGSERIAL PRIMARY KEY,
    session_id          TEXT NOT NULL REFERENCES mart.fact_sessions(session_id),
    date_key            INTEGER NOT NULL REFERENCES mart.dim_date(date_key),
    event_type          TEXT NOT NULL,   -- page_view / product_view / add_to_cart / checkout_start / purchase / search
    event_ts            TIMESTAMP NOT NULL,
    product_key         BIGINT REFERENCES mart.dim_product(product_key),
    event_sequence      SMALLINT NOT NULL
);
CREATE INDEX idx_fce_session ON mart.fact_customer_events(session_id);
CREATE INDEX idx_fce_type ON mart.fact_customer_events(event_type);
CREATE INDEX idx_fce_date ON mart.fact_customer_events(date_key);

-- Grain: one row per order header.
DROP TABLE IF EXISTS mart.fact_orders CASCADE;
CREATE TABLE mart.fact_orders (
    order_id            TEXT PRIMARY KEY,
    date_key            INTEGER NOT NULL REFERENCES mart.dim_date(date_key),
    order_ts            TIMESTAMP NOT NULL,
    customer_key        BIGINT NOT NULL REFERENCES mart.dim_customer(customer_key),
    session_id          TEXT REFERENCES mart.fact_sessions(session_id),
    channel_key         INTEGER NOT NULL REFERENCES mart.dim_channel(channel_key),
    campaign_key        BIGINT REFERENCES mart.dim_campaign(campaign_key),
    device_key          INTEGER NOT NULL REFERENCES mart.dim_device(device_key),
    geography_key       INTEGER NOT NULL REFERENCES mart.dim_geography(geography_key),
    is_bulk_order       BOOLEAN NOT NULL,
    gross_merchandise_value NUMERIC(14,2) NOT NULL CHECK (gross_merchandise_value >= 0),
    discount_amount     NUMERIC(14,2) NOT NULL CHECK (discount_amount >= 0),
    shipping_fee        NUMERIC(12,2) NOT NULL CHECK (shipping_fee >= 0),
    net_revenue         NUMERIC(14,2) NOT NULL,
    total_cost          NUMERIC(14,2) NOT NULL CHECK (total_cost >= 0),
    gross_profit        NUMERIC(14,2) NOT NULL,
    order_status        TEXT NOT NULL,   -- completed / cancelled
    is_first_order      BOOLEAN NOT NULL
);
CREATE INDEX idx_fo_date ON mart.fact_orders(date_key);
CREATE INDEX idx_fo_customer ON mart.fact_orders(customer_key);
CREATE INDEX idx_fo_campaign ON mart.fact_orders(campaign_key);
CREATE INDEX idx_fo_status ON mart.fact_orders(order_status);

-- Grain: one row per order line (order_id + product).
DROP TABLE IF EXISTS mart.fact_order_items CASCADE;
CREATE TABLE mart.fact_order_items (
    order_item_id       BIGSERIAL PRIMARY KEY,
    order_id            TEXT NOT NULL REFERENCES mart.fact_orders(order_id),
    date_key            INTEGER NOT NULL REFERENCES mart.dim_date(date_key),
    product_key         BIGINT NOT NULL REFERENCES mart.dim_product(product_key),
    customer_key        BIGINT NOT NULL REFERENCES mart.dim_customer(customer_key),
    quantity            INTEGER NOT NULL CHECK (quantity > 0),
    unit_price          NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    unit_cost           NUMERIC(12,2) NOT NULL CHECK (unit_cost > 0),
    line_discount       NUMERIC(12,2) NOT NULL CHECK (line_discount >= 0),
    line_gmv            NUMERIC(14,2) NOT NULL,
    line_net_revenue    NUMERIC(14,2) NOT NULL,
    line_cost           NUMERIC(14,2) NOT NULL,
    line_gross_profit   NUMERIC(14,2) NOT NULL,
    UNIQUE (order_id, product_key)
);
CREATE INDEX idx_foi_product ON mart.fact_order_items(product_key);
CREATE INDEX idx_foi_date ON mart.fact_order_items(date_key);

-- Grain: one row per campaign per day.
DROP TABLE IF EXISTS mart.fact_campaign_performance CASCADE;
CREATE TABLE mart.fact_campaign_performance (
    campaign_key        BIGINT NOT NULL REFERENCES mart.dim_campaign(campaign_key),
    date_key            INTEGER NOT NULL REFERENCES mart.dim_date(date_key),
    impressions         INTEGER NOT NULL CHECK (impressions >= 0),
    clicks              INTEGER NOT NULL CHECK (clicks >= 0),
    spend_inr           NUMERIC(14,2) NOT NULL CHECK (spend_inr >= 0),
    PRIMARY KEY (campaign_key, date_key),
    CONSTRAINT ck_clicks_le_impr CHECK (clicks <= impressions)
);

-- Grain: one row per returned order line.
DROP TABLE IF EXISTS mart.fact_returns CASCADE;
CREATE TABLE mart.fact_returns (
    return_id           BIGSERIAL PRIMARY KEY,
    order_id            TEXT NOT NULL REFERENCES mart.fact_orders(order_id),
    product_key         BIGINT NOT NULL REFERENCES mart.dim_product(product_key),
    date_key            INTEGER NOT NULL REFERENCES mart.dim_date(date_key),
    return_reason       TEXT NOT NULL,
    quantity_returned   INTEGER NOT NULL CHECK (quantity_returned > 0),
    refund_amount       NUMERIC(14,2) NOT NULL CHECK (refund_amount >= 0),
    UNIQUE (order_id, product_key)
);

-- Grain: one row per delivered order.
DROP TABLE IF EXISTS mart.fact_deliveries CASCADE;
CREATE TABLE mart.fact_deliveries (
    order_id            TEXT PRIMARY KEY REFERENCES mart.fact_orders(order_id),
    date_key            INTEGER NOT NULL REFERENCES mart.dim_date(date_key),
    geography_key       INTEGER NOT NULL REFERENCES mart.dim_geography(geography_key),
    promised_days       SMALLINT NOT NULL CHECK (promised_days > 0),
    actual_days         SMALLINT NOT NULL CHECK (actual_days > 0),
    delivered_on_time   BOOLEAN NOT NULL,
    carrier             TEXT NOT NULL
);
CREATE INDEX idx_fd_geo ON mart.fact_deliveries(geography_key);

-- Grain: one row per feedback submission.
DROP TABLE IF EXISTS mart.fact_customer_feedback CASCADE;
CREATE TABLE mart.fact_customer_feedback (
    feedback_id         BIGSERIAL PRIMARY KEY,
    order_id            TEXT NOT NULL REFERENCES mart.fact_orders(order_id),
    customer_key        BIGINT NOT NULL REFERENCES mart.dim_customer(customer_key),
    date_key            INTEGER NOT NULL REFERENCES mart.dim_date(date_key),
    csat_score          SMALLINT NOT NULL CHECK (csat_score BETWEEN 1 AND 5),
    raised_support_ticket BOOLEAN NOT NULL,
    ticket_category     TEXT,
    UNIQUE (order_id)
);

-- Grain: one row per initiative per month.
DROP TABLE IF EXISTS mart.fact_initiative_performance CASCADE;
CREATE TABLE mart.fact_initiative_performance (
    initiative_key      INTEGER NOT NULL REFERENCES mart.dim_business_initiative(initiative_key),
    month_key           INTEGER NOT NULL,
    target_value        NUMERIC(14,2) NOT NULL,
    actual_value        NUMERIC(14,2) NOT NULL,
    budget_allocated    NUMERIC(14,2) NOT NULL,
    budget_spent        NUMERIC(14,2) NOT NULL,
    milestone_completed BOOLEAN NOT NULL,
    PRIMARY KEY (initiative_key, month_key)
);

-- ops: pipeline audit
DROP TABLE IF EXISTS ops.pipeline_audit CASCADE;
CREATE TABLE ops.pipeline_audit (
    run_id              BIGSERIAL PRIMARY KEY,
    pipeline_step       TEXT NOT NULL,
    started_at          TIMESTAMP NOT NULL,
    finished_at         TIMESTAMP,
    duration_seconds    NUMERIC(10,3),
    source_records      BIGINT,
    loaded_records      BIGINT,
    rejected_records    BIGINT,
    status              TEXT NOT NULL,   -- success / failed / running
    message             TEXT
);

DROP TABLE IF EXISTS ops.quarantine CASCADE;
CREATE TABLE ops.quarantine (
    quarantine_id       BIGSERIAL PRIMARY KEY,
    run_id              BIGINT,
    source_table        TEXT NOT NULL,
    reason              TEXT NOT NULL,
    payload             JSONB NOT NULL,
    created_at          TIMESTAMP NOT NULL DEFAULT now()
);

DROP TABLE IF EXISTS ops.dq_results CASCADE;
CREATE TABLE ops.dq_results (
    dq_id               BIGSERIAL PRIMARY KEY,
    run_id              BIGINT,
    test_name           TEXT NOT NULL,
    test_category       TEXT NOT NULL,
    passed              BOOLEAN NOT NULL,
    observed_value      NUMERIC(18,4),
    threshold_value     NUMERIC(18,4),
    detail              TEXT,
    checked_at          TIMESTAMP NOT NULL DEFAULT now()
);
