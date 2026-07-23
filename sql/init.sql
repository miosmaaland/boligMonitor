CREATE TABLE IF NOT EXISTS raw_house_prices (
    period VARCHAR(20) NOT NULL,
    region VARCHAR(150) NOT NULL,
    housing_type VARCHAR(150) NOT NULL,
    price_index NUMERIC,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (period, region, housing_type)
);

CREATE TABLE IF NOT EXISTS raw_interest_rates (
    rate_date DATE PRIMARY KEY,
    policy_rate NUMERIC NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_house_prices_region
    ON raw_house_prices (region);

CREATE INDEX IF NOT EXISTS idx_house_prices_period
    ON raw_house_prices (period);