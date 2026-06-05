import hashlib
import sys

from db import get_connection, init_db


PASSWORD = "247195"
ACCOUNTS = [
    ("0901983771", "staff"),
    ("hagiangxinh247", "staff"),
    ("hagiang247", "staff"),
    ("0963417453", "customer"),
    ("0383224069", "customer"),
    ("0961952005", "customer"),
]
PROTECTED_USERNAMES = {"staff1", "staff2", "customer1", "customer2", "customer3"}


def password_hash(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def main():
    init_db()
    hashed_password = password_hash(PASSWORD)
    usernames = [username for username, _ in ACCOUNTS]

    if PROTECTED_USERNAMES.intersection(usernames):
        print("Aborted: repair list unexpectedly includes a protected test account.")
        return 1

    with get_connection() as connection:
        placeholders = ", ".join("?" for _ in usernames)
        connection.execute(
            f"DELETE FROM users WHERE username IN ({placeholders})",
            usernames,
        )

        for username, role in ACCOUNTS:
            connection.execute(
                """
                INSERT INTO users (
                    username,
                    password_hash,
                    role,
                    display_name
                )
                VALUES (?, ?, ?, ?)
                """,
                (username, hashed_password, role, username),
            )

        rows = connection.execute(
            f"""
            SELECT username, display_name, role
            FROM users
            WHERE username IN ({placeholders})
            ORDER BY username
            """,
            usernames,
        ).fetchall()

        if len(rows) != len(ACCOUNTS):
            print(f"Repair failed: expected {len(ACCOUNTS)} accounts, found {len(rows)}.")
            return 1

        expected_roles = dict(ACCOUNTS)
        for row in rows:
            username = row["username"]
            if row["display_name"] != username:
                print(f"Repair failed: display_name mismatch for {username}.")
                return 1
            if row["role"] != expected_roles[username]:
                print(f"Repair failed: role mismatch for {username}.")
                return 1
            user = connection.execute(
                """
                SELECT id, username, role, display_name
                FROM users
                WHERE username = ? AND password_hash = ?
                """,
                (username, hashed_password),
            ).fetchone()
            if not user:
                print(f"Repair failed: login verification failed for {username}.")
                return 1

    print("User repair complete. Login verification passed for all 6 accounts.")
    print("Staff: 0901983771, hagiangxinh247, hagiang247")
    print("Customers: 0963417453, 0383224069, 0961952005")
    print("Password for all repaired accounts: 247195")
    return 0


if __name__ == "__main__":
    sys.exit(main())
