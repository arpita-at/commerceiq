-- ============================================================
-- DIMENSIONS.  Grain is documented on every table.
-- ============================================================

-- Grain: one row per calendar date.
DROP TABLE IF EXISTS mart.dim_date CASCADE;
CREATE TABLE mart.dim_date (
    date_key            INTEGER PRIMARY KEY,           -- yyyymmdd
    full_date           DATE        NOT NULL UNIQUE,
    day_of_week         SMALLINT    NOT NULL,          -- 1=Monday
    day_name            TEXT        NOT NULL,
    is_weekend          BOOLEAN     NOT NULL,
    week_of_year        SMALLINT    NOT NULL,
    month_num           SMALLINT    NOT NULL,
    month_name          TEXT        NOT NULL,
    month_key           INTEGER     NOT NULL,          -- yyyymm
    quarter_num         SMALLINT    NOT NULL,
    year_num            SMALLINT    NOT NULL,
    fiscal_year         SMALLINT    NOT NULL,          -- India FY, Apr-Mar
    fiscal_quarter      SMALLINT    NOT NULL,
    is_festive_season   BOOLEAN     NOT NULL           -- Oct-Nov India peak
);
CREATE INDEX idx_dim_date_month ON mart.dim_date(month_key);

-- Grain: one row per business customer account.
DROP TABLE IF EXISTS mart.dim_customer CASCADE;
CREATE TABLE mart.dim_customer (
    customer_key        BIGSERIAL PRIMARY KEY,
    customer_id         TEXT        NOT NULL UNIQUE,
    segment             TEXT        NOT NULL,   -- SMB / Enterprise / Retailer / Education / Healthcare / Hospitality / Independent Professional
    industry            TEXT        NOT NULL,
    employee_band       TEXT        NOT NULL,
    signup_date         DATE        NOT NULL,
    signup_date_key     INTEGER     NOT NULL REFERENCES mart.dim_date(date_key),
    acquisition_channel TEXT        NOT NULL,
    acquisition_campaign_id TEXT,
    geography_key       INTEGER     NOT NULL,
    is_bulk_buyer       BOOLEAN     NOT NULL,
    credit_terms_days   SMALLINT    NOT NULL,
    CONSTRAINT ck_cust_segment CHECK (segment <> '')
);
CREATE INDEX idx_dim_customer_segment ON mart.dim_customer(segment);
CREATE INDEX idx_dim_customer_signup ON mart.dim_customer(signup_date_key);

-- Grain: one row per sellable product.
DROP TABLE IF EXISTS mart.dim_product CASCADE;
CREATE TABLE mart.dim_product (
    product_key         BIGSERIAL PRIMARY KEY,
    product_id          TEXT        NOT NULL UNIQUE,
    product_name        TEXT        NOT NULL,
    category            TEXT        NOT NULL,
    sub_category        TEXT        NOT NULL,
    brand               TEXT        NOT NULL,
    unit_price          NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    unit_cost           NUMERIC(12,2) NOT NULL CHECK (unit_cost > 0),
    is_bulk_eligible    BOOLEAN     NOT NULL,
    launch_date         DATE        NOT NULL,
    CONSTRAINT ck_margin_sane CHECK (unit_cost < unit_price)
);
CREATE INDEX idx_dim_product_cat ON mart.dim_product(category);

-- Grain: one row per marketing campaign.
DROP TABLE IF EXISTS mart.dim_campaign CASCADE;
CREATE TABLE mart.dim_campaign (
    campaign_key        BIGSERIAL PRIMARY KEY,
    campaign_id         TEXT        NOT NULL UNIQUE,
    campaign_name       TEXT        NOT NULL,
    objective           TEXT        NOT NULL,   -- Acquisition / Repeat / Bulk / Seasonal / Category / Onboarding
    channel             TEXT        NOT NULL,
    start_date          DATE        NOT NULL,
    end_date            DATE        NOT NULL,
    planned_budget_inr  NUMERIC(14,2) NOT NULL CHECK (planned_budget_inr >= 0),
    target_category     TEXT,
    target_segment      TEXT,
    initiative_id       TEXT,
    CONSTRAINT ck_campaign_dates CHECK (end_date >= start_date)
);

-- Grain: one row per traffic acquisition channel.
DROP TABLE IF EXISTS mart.dim_channel CASCADE;
CREATE TABLE mart.dim_channel (
    channel_key         SERIAL PRIMARY KEY,
    channel_name        TEXT        NOT NULL UNIQUE,
    channel_group       TEXT        NOT NULL,   -- Paid / Organic / Owned / Referral
    is_paid             BOOLEAN     NOT NULL
);

-- Grain: one row per city.
DROP TABLE IF EXISTS mart.dim_geography CASCADE;
CREATE TABLE mart.dim_geography (
    geography_key       SERIAL PRIMARY KEY,
    city                TEXT        NOT NULL,
    state               TEXT        NOT NULL,
    region              TEXT        NOT NULL,   -- North / South / East / West
    tier                SMALLINT    NOT NULL CHECK (tier BETWEEN 1 AND 3),
    UNIQUE (city, state)
);

-- Grain: one row per device category.
DROP TABLE IF EXISTS mart.dim_device CASCADE;
CREATE TABLE mart.dim_device (
    device_key          SERIAL PRIMARY KEY,
    device_type         TEXT        NOT NULL UNIQUE  -- Desktop / Mobile / Tablet
);

-- Grain: one row per tracked business initiative.
DROP TABLE IF EXISTS mart.dim_business_initiative CASCADE;
CREATE TABLE mart.dim_business_initiative (
    initiative_key      SERIAL PRIMARY KEY,
    initiative_id       TEXT        NOT NULL UNIQUE,
    initiative_name     TEXT        NOT NULL,
    business_objective  TEXT        NOT NULL,
    owner_role          TEXT        NOT NULL,
    start_date          DATE        NOT NULL,
    end_date            DATE        NOT NULL,
    target_kpi_name     TEXT        NOT NULL,
    target_kpi_value    NUMERIC(14,2) NOT NULL,
    budget_inr          NUMERIC(14,2) NOT NULL,
    CONSTRAINT ck_init_dates CHECK (end_date >= start_date)
);
