CREATE DATABASE IF NOT EXISTS banking;
USE banking;

CREATE TABLE IF NOT EXISTS accounts (
    account_id VARCHAR(50) PRIMARY KEY,
    preferred_username VARCHAR(100) NOT NULL UNIQUE,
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