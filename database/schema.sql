PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'landlord', 'tenant')),
    wallet_address TEXT DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS properties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    landlord_id INTEGER NOT NULL REFERENCES users(id),
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    description TEXT DEFAULT '',
    monthly_rent REAL NOT NULL CHECK (monthly_rent >= 0),
    security_deposit REAL NOT NULL DEFAULT 0 CHECK (security_deposit >= 0),
    property_type TEXT NOT NULL DEFAULT 'Apartment',
    bedrooms INTEGER NOT NULL DEFAULT 1,
    image_path TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Available' CHECK (status IN ('Available', 'Rented', 'Maintenance')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS rental_agreements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    property_id INTEGER NOT NULL REFERENCES properties(id),
    landlord_id INTEGER NOT NULL REFERENCES users(id),
    tenant_id INTEGER NOT NULL REFERENCES users(id),
    monthly_rent REAL NOT NULL,
    security_deposit REAL NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    duration_months INTEGER NOT NULL,
    payment_schedule TEXT NOT NULL DEFAULT 'Monthly',
    status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Active', 'Completed', 'Terminated')),
    contract_address TEXT DEFAULT '',
    chain_rent_wei TEXT DEFAULT '',
    chain_deposit_wei TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agreement_id INTEGER NOT NULL REFERENCES rental_agreements(id),
    property_id INTEGER NOT NULL REFERENCES properties(id),
    payer_id INTEGER NOT NULL REFERENCES users(id),
    amount REAL NOT NULL CHECK (amount >= 0),
    payment_type TEXT NOT NULL CHECK (payment_type IN ('Rent', 'Security Deposit', 'Refund')),
    payment_status TEXT NOT NULL DEFAULT 'Completed',
    transaction_hash TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS security_deposits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agreement_id INTEGER NOT NULL UNIQUE REFERENCES rental_agreements(id),
    amount REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'Held' CHECK (status IN ('Held', 'Refunded', 'Released')),
    transaction_hash TEXT DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS blockchain_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agreement_id INTEGER REFERENCES rental_agreements(id),
    property_id INTEGER REFERENCES properties(id),
    transaction_type TEXT NOT NULL,
    amount REAL NOT NULL DEFAULT 0,
    sender_wallet TEXT DEFAULT '',
    receiver_wallet TEXT DEFAULT '',
    transaction_hash TEXT DEFAULT '',
    network TEXT NOT NULL DEFAULT 'SQLite Demo',
    currency TEXT NOT NULL DEFAULT 'USD',
    status TEXT NOT NULL DEFAULT 'Simulated',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    message TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
