CREATE DATABASE IF NOT EXISTS banking;
USE banking;

CREATE TABLE IF NOT EXISTS accounts (
    account_id VARCHAR(50) PRIMARY KEY,
    preferred_username VARCHAR(100) NOT NULL,
    client_id VARCHAR(50) NOT NULL,
    account_type ENUM('Savings', 'Checking', 'Business') NOT NULL,
    account_status ENUM('Active', 'Inactive', 'Pending') NOT NULL DEFAULT 'Pending',
    opening_date DATE NOT NULL,
    initial_deposit DECIMAL(15, 2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'SGD',
    branch_id VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    INDEX idx_client_id (client_id),
    INDEX idx_preferred_username (preferred_username),
    INDEX idx_account_status (account_status),
    INDEX idx_is_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Seed data mirroring the frontend mock accounts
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
ON DUPLICATE KEY UPDATE
    preferred_username = VALUES(preferred_username),
    account_status = VALUES(account_status),
    initial_deposit = VALUES(initial_deposit),
    currency = VALUES(currency),
    branch_id = VALUES(branch_id),
    is_active = VALUES(is_active);