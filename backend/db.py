from pathlib import Path
import sqlite3


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "agribank_interaction.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    with get_connection() as connection:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        run_migrations(connection)


def run_migrations(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS appraisal_appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loan_profile_id INTEGER NOT NULL UNIQUE,
            staff_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            appraisal_date TEXT NOT NULL,
            appraisal_time TEXT NOT NULL DEFAULT '09:00',
            required_documents TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'scheduled'
                CHECK (status IN ('scheduled', 'confirmed')),
            confirmed_at TEXT,
            completed_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (loan_profile_id) REFERENCES loan_profiles(id),
            FOREIGN KEY (staff_id) REFERENCES users(id),
            FOREIGN KEY (customer_id) REFERENCES users(id)
        )
        """
    )

    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(appraisal_appointments)")
    }
    safe_alters = {
        "appraisal_time": "ALTER TABLE appraisal_appointments ADD COLUMN appraisal_time TEXT NOT NULL DEFAULT '09:00'",
        "status": "ALTER TABLE appraisal_appointments ADD COLUMN status TEXT NOT NULL DEFAULT 'scheduled'",
        "confirmed_at": "ALTER TABLE appraisal_appointments ADD COLUMN confirmed_at TEXT",
        "completed_at": "ALTER TABLE appraisal_appointments ADD COLUMN completed_at TEXT",
        "updated_at": "ALTER TABLE appraisal_appointments ADD COLUMN updated_at TEXT",
    }

    for column_name, statement in safe_alters.items():
        if column_name not in columns:
            connection.execute(statement)

    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_appraisal_appointments_customer
        ON appraisal_appointments (customer_id, appraisal_date DESC)
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS document_completions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id INTEGER NOT NULL UNIQUE,
            loan_profile_id INTEGER NOT NULL,
            staff_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            required_documents TEXT NOT NULL,
            provided_documents TEXT NOT NULL,
            missing_documents TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending_supplement'
                CHECK (status IN ('pending_supplement', 'complete')),
            customer_confirmed_at TEXT,
            completed_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (appointment_id) REFERENCES appraisal_appointments(id),
            FOREIGN KEY (loan_profile_id) REFERENCES loan_profiles(id),
            FOREIGN KEY (staff_id) REFERENCES users(id),
            FOREIGN KEY (customer_id) REFERENCES users(id)
        )
        """
    )

    completion_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(document_completions)")
    }
    completion_safe_alters = {
        "customer_confirmed_at": "ALTER TABLE document_completions ADD COLUMN customer_confirmed_at TEXT",
        "completed_at": "ALTER TABLE document_completions ADD COLUMN completed_at TEXT",
        "updated_at": "ALTER TABLE document_completions ADD COLUMN updated_at TEXT",
    }

    for column_name, statement in completion_safe_alters.items():
        if column_name not in completion_columns:
            connection.execute(statement)

    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_document_completions_customer
        ON document_completions (customer_id, status, updated_at DESC)
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS loan_decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_completion_id INTEGER NOT NULL UNIQUE,
            loan_profile_id INTEGER NOT NULL,
            staff_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            decision TEXT NOT NULL CHECK (decision IN ('approval', 'rejection')),
            rejection_reason TEXT,
            proposed_solution TEXT,
            disbursement_date TEXT,
            receiving_method TEXT NOT NULL DEFAULT 'Bank Transfer / Cash at counter',
            confirmation_deadline TEXT,
            customer_confirmed_at TEXT,
            disbursed_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (document_completion_id) REFERENCES document_completions(id),
            FOREIGN KEY (loan_profile_id) REFERENCES loan_profiles(id),
            FOREIGN KEY (staff_id) REFERENCES users(id),
            FOREIGN KEY (customer_id) REFERENCES users(id)
        )
        """
    )

    decision_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(loan_decisions)")
    }
    decision_safe_alters = {
        "receiving_method": "ALTER TABLE loan_decisions ADD COLUMN receiving_method TEXT NOT NULL DEFAULT 'Bank Transfer / Cash at counter'",
        "confirmation_deadline": "ALTER TABLE loan_decisions ADD COLUMN confirmation_deadline TEXT",
        "customer_confirmed_at": "ALTER TABLE loan_decisions ADD COLUMN customer_confirmed_at TEXT",
        "disbursed_at": "ALTER TABLE loan_decisions ADD COLUMN disbursed_at TEXT",
        "updated_at": "ALTER TABLE loan_decisions ADD COLUMN updated_at TEXT",
    }

    for column_name, statement in decision_safe_alters.items():
        if column_name not in decision_columns:
            connection.execute(statement)

    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_loan_decisions_customer
        ON loan_decisions (customer_id, updated_at DESC)
        """
    )
