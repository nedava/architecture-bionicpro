CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    country VARCHAR(2),
    is_active BOOLEAN DEFAULT true
);

INSERT INTO users (id, email, country) VALUES
(1, 'prothetic1@example.com', 'US'),
(2, 'prothetic2@example.com', 'DE'),
(3, 'prothetic3@example.com', 'UK');