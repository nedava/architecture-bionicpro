CREATE TABLE telemetry
(
    telemetry_id UInt64,
    metric_type LowCardinality(String),
    metric_value Float64,
    timestamp DateTime64(3, 'UTC'),

    user_id UInt32,
    email String,
    country LowCardinality(FixedString(2)),
    is_active UInt8,

    date Date MATERIALIZED toDate(timestamp),
    month UInt8 MATERIALIZED toMonth(timestamp),
    quarter UInt8 MATERIALIZED toQuarter(timestamp),
    year UInt16 MATERIALIZED toYear(timestamp)
)
ENGINE = MergeTree()
PARTITION BY (year, quarter)
ORDER BY (user_id, date, metric_type)
SETTINGS index_granularity = 8192;