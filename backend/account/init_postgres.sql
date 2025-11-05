-- PostgreSQL version of init.sql

-- Drop table if exists (for clean setup)
DROP TABLE IF EXISTS accounts CASCADE;

-- Create accounts table
CREATE TABLE accounts (
    account_id VARCHAR(50) PRIMARY KEY,
    preferred_username VARCHAR(100) NOT NULL,
    client_id VARCHAR(50) NOT NULL,
    account_type VARCHAR(20) NOT NULL CHECK (account_type IN ('Savings', 'Checking', 'Business')),
    account_status VARCHAR(20) NOT NULL DEFAULT 'Pending' CHECK (account_status IN ('Active', 'Inactive', 'Pending')),
    opening_date DATE NOT NULL,
    initial_deposit DECIMAL(15, 2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'SGD',
    branch_id VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- Create indexes
CREATE INDEX idx_client_id ON accounts(client_id);
CREATE INDEX idx_preferred_username ON accounts(preferred_username);
CREATE INDEX idx_account_status ON accounts(account_status);
CREATE INDEX idx_is_active ON accounts(is_active);

-- Create trigger to auto-update updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_accounts_updated_at BEFORE UPDATE ON accounts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert seed data
INSERT INTO accounts (
    account_id,
    preferred_username,
    client_id,
    account_type,
    account_status,
    opening_date,
    initial_deposit,
    currency,
    branch_id,
    is_active
)
VALUES
    ('ACCT-1001', 'fayaz', 'C001', 'Savings', 'Active', '2023-04-18', 12500.75, 'SGD', 'SG-001', TRUE),
    ('ACCT-1002', 'agentuser', 'C002', 'Checking', 'Pending', '2024-08-01', 5000.00, 'SGD', 'SG-002', TRUE),
    ('ACCT-2001', 'agentuser', 'C003', 'Business', 'Active', '2022-12-11', 45200.50, 'SGD', 'SG-003', TRUE),
    ('ACCT-2002', 'agentuser', 'C004', 'Savings', 'Inactive', '2021-05-23', 9800.00, 'USD', 'NY-104', FALSE)
ON CONFLICT (account_id) DO UPDATE SET
    preferred_username = EXCLUDED.preferred_username,
    account_status = EXCLUDED.account_status,
    initial_deposit = EXCLUDED.initial_deposit,
    currency = EXCLUDED.currency,
    branch_id = EXCLUDED.branch_id,
    is_active = EXCLUDED.is_active,
    updated_at = CURRENT_TIMESTAMP;
