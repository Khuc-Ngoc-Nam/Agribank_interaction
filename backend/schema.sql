CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('staff', 'customer')),
    display_name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS loan_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    staff_id INTEGER NOT NULL,
    customer_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    age INTEGER NOT NULL,
    gender TEXT NOT NULL,
    address TEXT NOT NULL,
    marital_status TEXT NOT NULL,
    occupation TEXT NOT NULL,
    income REAL NOT NULL,
    loan_purpose TEXT NOT NULL,
    cic_credit_history TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (staff_id) REFERENCES users(id),
    FOREIGN KEY (customer_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipient_user_id INTEGER NOT NULL,
    actor_user_id INTEGER NOT NULL,
    loan_profile_id INTEGER,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (recipient_user_id) REFERENCES users(id),
    FOREIGN KEY (actor_user_id) REFERENCES users(id),
    FOREIGN KEY (loan_profile_id) REFERENCES loan_profiles(id)
);

CREATE INDEX IF NOT EXISTS idx_notifications_recipient_created
ON notifications (recipient_user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_loan_profiles_customer
ON loan_profiles (customer_id, created_at DESC);
