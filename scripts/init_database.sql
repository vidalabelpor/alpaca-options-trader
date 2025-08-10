-- Initialize Options Trading Database
-- Run this first: psql -U postgres -f init_database.sql

CREATE DATABASE options_trading;
CREATE USER options_trader WITH ENCRYPTED PASSWORD 'CHANGE_THIS_NOW';
GRANT ALL PRIVILEGES ON DATABASE options_trading TO options_trader;

\c options_trading;

-- Options contracts table
CREATE TABLE IF NOT EXISTS options_contracts (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(10) NOT NULL,
    expiration DATE NOT NULL,
    strike DECIMAL(10,2) NOT NULL,
    option_type CHAR(1) NOT NULL CHECK (option_type IN ('C', 'P')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, expiration, strike, option_type)
);

-- Market data time series
CREATE TABLE IF NOT EXISTS market_data (
    id BIGSERIAL PRIMARY KEY,
    contract_id INTEGER REFERENCES options_contracts(id),
    timestamp TIMESTAMP NOT NULL,
    bid DECIMAL(10,4),
    ask DECIMAL(10,4),
    last DECIMAL(10,4),
    volume INTEGER,
    open_interest INTEGER,
    implied_volatility DECIMAL(6,4),
    delta DECIMAL(5,4),
    gamma DECIMAL(6,5),
    theta DECIMAL(6,4),
    vega DECIMAL(6,4),
    underlying_price DECIMAL(10,2)
);

-- Trades table
CREATE TABLE IF NOT EXISTS trades (
    id SERIAL PRIMARY KEY,
    trade_id VARCHAR(50) UNIQUE NOT NULL,
    contract_id INTEGER REFERENCES options_contracts(id),
    signal_id VARCHAR(50),
    strategy VARCHAR(50),
    quantity INTEGER NOT NULL,
    side VARCHAR(10) NOT NULL,
    entry_date TIMESTAMP NOT NULL,
    entry_price DECIMAL(10,4) NOT NULL,
    exit_date TIMESTAMP,
    exit_price DECIMAL(10,4),
    pnl DECIMAL(10,2),
    commission DECIMAL(10,2),
    status VARCHAR(20) DEFAULT 'OPEN',
    metadata JSONB
);

-- Portfolio snapshots
CREATE TABLE IF NOT EXISTS portfolio_snapshots (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    total_value DECIMAL(12,2),
    cash_balance DECIMAL(12,2),
    positions_value DECIMAL(12,2),
    total_delta DECIMAL(10,2),
    total_gamma DECIMAL(10,4),
    total_theta DECIMAL(10,2),
    total_vega DECIMAL(10,2),
    margin_used DECIMAL(12,2),
    daily_pnl DECIMAL(10,2)
);

-- Create indexes for performance
CREATE INDEX idx_market_data_timestamp ON market_data(timestamp);
CREATE INDEX idx_market_data_contract_time ON market_data(contract_id, timestamp);
CREATE INDEX idx_trades_entry_date ON trades(entry_date);
CREATE INDEX idx_trades_status ON trades(status);
CREATE INDEX idx_portfolio_timestamp ON portfolio_snapshots(timestamp);

-- Create views for common queries
CREATE VIEW active_positions AS
SELECT 
    t.*,
    oc.symbol,
    oc.strike,
    oc.expiration,
    oc.option_type
FROM trades t
JOIN options_contracts oc ON t.contract_id = oc.id
WHERE t.status = 'OPEN';

CREATE VIEW daily_pnl AS
SELECT 
    DATE(timestamp) as date,
    SUM(daily_pnl) as total_pnl,
    AVG(total_value) as avg_portfolio_value
FROM portfolio_snapshots
GROUP BY DATE(timestamp);
