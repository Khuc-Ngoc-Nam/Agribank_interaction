import hashlib
import sys
import argparse

from db import get_connection, init_db


PASSWORD = "2471295"
DEMO_PASSWORD = "247195"
SEED_USERS = [
    ("staff1", "staff", "Staff 1"),
    ("staff2", "staff", "Staff 2"),
    ("customer1", "customer", "Customer 1"),
    ("customer2", "customer", "Customer 2"),
    ("customer3", "customer", "Customer 3"),
]
DEMO_USERS = [
    ("0963417453", "customer", "Demo Customer 0963417453"),
    ("0383224069", "customer", "Demo Customer 0383224069"),
    ("0961952005", "customer", "Demo Customer 0961952005"),
    ("0901983771", "staff", "Demo Staff 0901983771"),
    ("hagiangxinh247", "staff", "Demo Staff hagiangxinh247"),
    ("hagiang247", "staff", "Demo Staff hagiang247"),
]


def password_hash(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def seed_users():
    init_db()
    allowed_usernames = {
        username
        for username, _, _ in [*SEED_USERS, *DEMO_USERS]
    }

    with get_connection() as connection:
        existing = connection.execute(
            "SELECT username FROM users ORDER BY username"
        ).fetchall()
        existing_usernames = {row["username"] for row in existing}
        extra_usernames = existing_usernames - allowed_usernames

        if extra_usernames:
            print(
                "Seed aborted: users table contains accounts outside the required seed set."
            )
            print("Extra accounts: " + ", ".join(sorted(extra_usernames)))
            print("Remove those accounts manually before reseeding.")
            return 1

        for username, role, display_name in SEED_USERS:
            connection.execute(
                """
                INSERT INTO users (username, password_hash, role, display_name)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(username) DO UPDATE SET
                    password_hash = excluded.password_hash,
                    role = excluded.role,
                    display_name = excluded.display_name
                """,
                (username, password_hash(PASSWORD), role, display_name),
            )

        base_count = connection.execute(
            """
            SELECT COUNT(*) AS count
            FROM users
            WHERE username IN (?, ?, ?, ?, ?)
            """,
            tuple(username for username, _, _ in SEED_USERS),
        ).fetchone()["count"]
        if base_count != 5:
            print(f"Seed failed: expected 5 base users, found {base_count}.")
            return 1

    print("Seed complete: the 5 base users are available.")
    print("Accounts: staff1, staff2, customer1, customer2, customer3")
    print("Password for base accounts: 2471295")
    return 0


def seed_demo_users():
    init_db()
    inserted = []
    skipped = []

    with get_connection() as connection:
        for username, role, display_name in DEMO_USERS:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO users (
                    username,
                    password_hash,
                    role,
                    display_name
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    username,
                    password_hash(DEMO_PASSWORD),
                    role,
                    display_name,
                ),
            )
            if cursor.rowcount:
                inserted.append(username)
            else:
                skipped.append(username)

    print("Demo seed complete.")
    print("Inserted accounts: " + (", ".join(inserted) if inserted else "none"))
    print("Skipped existing accounts: " + (", ".join(skipped) if skipped else "none"))
    print("Password for demo accounts: 247195")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed Agribank interaction users.")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Append the approved live-demo accounts without modifying existing users.",
    )
    args = parser.parse_args()

    if args.demo:
        sys.exit(seed_demo_users())
    sys.exit(seed_users())
