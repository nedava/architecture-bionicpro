CREATE TABLE telemetry (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    metric_type VARCHAR(50) NOT NULL,
    metric_value DOUBLE PRECISION NOT NULL,
    timestamp TIMESTAMP DEFAULT NOW()
);

INSERT INTO telemetry (user_id, metric_type, metric_value, timestamp) VALUES
(1, 'temperature', 23.5, '2025-12-14 10:00:00'),
(1, 'humidity', 65.2, '2025-12-15 10:00:00'),
(1, 'humidity', 66.2, '2025-12-15 10:01:00'),
(1, 'temperature', 24.1, '2025-12-13 10:01:00'),
(1, 'temperature', 24.4, '2025-12-14 10:02:00'),
(2, 'temperature', 22.8, '2025-12-15 10:02:00'),
(2, 'temperature', 23.8, '2025-12-15 10:03:00'),
(2, 'pressure', 1013.2, '2025-12-15 10:03:00'),
(2, 'pressure', 1015.2, '2025-12-16 10:04:00'),
(2, 'pressure', 1017.2, '2025-12-16 10:05:00');