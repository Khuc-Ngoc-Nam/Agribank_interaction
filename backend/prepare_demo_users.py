import hashlib
import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "agribank_interaction.db"

DELETE_USERNAMES = ["staff1", "staff2", "customer1", "customer2", "customer3"]

NEW_USERS = [
    ("Ha Giang", "staff"),
    ("Dinh Ha Giang", "staff"),
    ("Staff test 1", "staff"),
    ("Staff test 2", "staff"),
    ("Staff test 3", "staff"),
    ("Customer - Test 1", "customer"),
    ("Customer - Test 2", "customer"),
    ("Customer - Test 3", "customer"),
    ("Customer - Test 4", "customer"),
    ("Customer - Test 5", "customer"),
]

PASSWORD = "247195"
PASSWORD_HASH = hashlib.sha256(PASSWORD.encode("utf-8")).hexdigest()


def placeholders(values):
    return ", ".join("?" for _ in values)


def main():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")

        old_rows = conn.execute(
            f"""
            SELECT id
            FROM users
            WHERE username IN ({placeholders(DELETE_USERNAMES)})
            """,
            DELETE_USERNAMES,
        ).fetchall()
        old_user_ids = [row["id"] for row in old_rows]

        if old_user_ids:
            user_ph = placeholders(old_user_ids)
            loan_profile_rows = conn.execute(
                f"""
                SELECT id
                FROM loan_profiles
                WHERE staff_id IN ({user_ph}) OR customer_id IN ({user_ph})
                """,
                [*old_user_ids, *old_user_ids],
            ).fetchall()
            loan_profile_ids = [row["id"] for row in loan_profile_rows]

            if loan_profile_ids:
                profile_ph = placeholders(loan_profile_ids)
                conn.execute(
                    f"DELETE FROM loan_decisions WHERE loan_profile_id IN ({profile_ph})",
                    loan_profile_ids,
                )
                conn.execute(
                    f"DELETE FROM document_completions WHERE loan_profile_id IN ({profile_ph})",
                    loan_profile_ids,
                )
                conn.execute(
                    f"DELETE FROM appraisal_appointments WHERE loan_profile_id IN ({profile_ph})",
                    loan_profile_ids,
                )
                conn.execute(
                    f"DELETE FROM notifications WHERE loan_profile_id IN ({profile_ph})",
                    loan_profile_ids,
                )
                conn.execute(
                    f"DELETE FROM loan_profiles WHERE id IN ({profile_ph})",
                    loan_profile_ids,
                )

            conn.execute(
                f"""
                DELETE FROM notifications
                WHERE recipient_user_id IN ({user_ph}) OR actor_user_id IN ({user_ph})
                """,
                [*old_user_ids, *old_user_ids],
            )
            conn.execute(
                f"DELETE FROM users WHERE id IN ({user_ph})",
                old_user_ids,
            )

        for username, role in NEW_USERS:
            conn.execute(
                """
                INSERT INTO users (username, password_hash, role, display_name)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(username) DO UPDATE SET
                    password_hash = excluded.password_hash,
                    role = excluded.role,
                    display_name = excluded.display_name
                """,
                (username, PASSWORD_HASH, role, username),
            )

        usernames = [username for username, _ in NEW_USERS]
        rows = conn.execute(
            f"""
            SELECT username, display_name, role
            FROM users
            WHERE username IN ({placeholders(usernames)})
            ORDER BY role DESC, username
            """,
            usernames,
        ).fetchall()

        if len(rows) != len(NEW_USERS):
            raise SystemExit(f"Expected {len(NEW_USERS)} new users, found {len(rows)}.")

        for username, role in NEW_USERS:
            verified = conn.execute(
                """
                SELECT id
                FROM users
                WHERE username = ?
                    AND display_name = ?
                    AND role = ?
                    AND password_hash = ?
                """,
                (username, username, role, PASSWORD_HASH),
            ).fetchone()
            if not verified:
                raise SystemExit(f"Verification failed for {username}.")

    print("Demo user preparation complete.")
    print("Deleted old placeholder accounts: " + ", ".join(DELETE_USERNAMES))
    print("Inserted or updated 10 demo accounts.")
    print("Password for all new accounts: 247195")


if __name__ == "__main__":
    main()
