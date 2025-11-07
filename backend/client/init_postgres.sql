-- PostgreSQL version of init.sql for Client Service
-- Creates the clients table in Aurora PostgreSQL

-- Drop table if exists (for clean setup)
DROP TABLE IF EXISTS clients CASCADE;

-- Create clients table
CREATE TABLE clients (
    client_id VARCHAR(50) PRIMARY KEY,
    agent_id VARCHAR(50) NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender VARCHAR(20) NOT NULL CHECK (gender IN ('Male', 'Female', 'Non-binary', 'Prefer not to say')),
    email VARCHAR(120) NOT NULL UNIQUE,
    phone VARCHAR(15) NOT NULL UNIQUE,
    address VARCHAR(100) NOT NULL,
    city VARCHAR(50) NOT NULL,
    state VARCHAR(50) NOT NULL,
    country VARCHAR(50) NOT NULL DEFAULT 'Singapore',
    postal_code VARCHAR(10) NOT NULL,
    verification_status VARCHAR(20) NOT NULL DEFAULT 'Pending' CHECK (verification_status IN ('Pending', 'Verified', 'Rejected')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- Create indexes
CREATE INDEX idx_agent_id ON clients(agent_id);
CREATE INDEX idx_email ON clients(email);
CREATE INDEX idx_phone ON clients(phone);
CREATE INDEX idx_is_active ON clients(is_active);

-- Create trigger to auto-update updated_at
CREATE OR REPLACE FUNCTION update_clients_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_clients_updated_at BEFORE UPDATE ON clients
    FOR EACH ROW EXECUTE FUNCTION update_clients_updated_at_column();

-- Insert seed data (optional - for testing)
INSERT INTO clients (
    client_id,
    agent_id,
    first_name,
    last_name,
    date_of_birth,
    gender,
    email,
    phone,
    address,
    city,
    state,
    country,
    postal_code,
    verification_status,
    is_active
)
VALUES
    ('CLI-001', 'fayaz', 'Aisha', 'Tan', '1989-03-12', 'Female', 'aisha.tan@example.com', '6598765432', '123 Orchard Road', 'Singapore', 'Central', 'Singapore', '238888', 'Verified', TRUE),
    ('CLI-002', 'shahul', 'Rahul', 'Menon', '1984-11-02', 'Male', 'rahul.menon@example.com', '6587654321', '88 Holland Avenue', 'Singapore', 'Central', 'Singapore', '278123', 'Pending', TRUE),
    ('CLI-003', 'shahul', 'Mei', 'Liu', '1992-07-21', 'Female', 'mei.liu@example.com', '6512345678', '45 Tampines Street', 'Singapore', 'East', 'Singapore', '520045', 'Verified', TRUE),
    ('CLI-004', 'agentuser', 'Daniel', 'Khoo', '1987-09-15', 'Male', 'daniel.khoo@example.com', '6591234567', '12 Marina Bay', 'Singapore', 'Central', 'Singapore', '018956', 'Rejected', FALSE)
ON CONFLICT (client_id) DO UPDATE SET
    first_name = EXCLUDED.first_name,
    last_name = EXCLUDED.last_name,
    email = EXCLUDED.email,
    phone = EXCLUDED.phone,
    verification_status = EXCLUDED.verification_status,
    is_active = EXCLUDED.is_active,
    updated_at = CURRENT_TIMESTAMP;

