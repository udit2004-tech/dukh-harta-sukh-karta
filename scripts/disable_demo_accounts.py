"""One-time cleanup for databases created by older versions that seeded
demo accounts unconditionally (DH-01).

Usage:
    python scripts/disable_demo_accounts.py <path-to-app.db> [--dry-run]
        [--email extra-demo@example.local ...]

For each matching account it sets status='blocked', replaces the password
hash with an unusable value, and bumps session_version so existing sessions
stop working. It never prints passwords or hashes. Back up the database
file before running it against a real deployment. The real administrator
account (ADMIN_EMAIL) is never touched unless you pass it via --email.
"""
import argparse
import sqlite3
import sys

# Emails used by the old unconditional seed. Emails only, no credentials.
DEFAULT_DEMO_EMAILS = ("admin@dukhharta.local", "user@demo.local")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db_path", help="Path to the SQLite database file")
    parser.add_argument("--dry-run", action="store_true",
                        help="Only report matching accounts; change nothing")
    parser.add_argument("--email", action="append", default=[],
                        help="Additional demo email to disable (repeatable)")
    args = parser.parse_args(argv)

    emails = [e.strip().lower() for e in (*DEFAULT_DEMO_EMAILS, *args.email) if e.strip()]
    conn = sqlite3.connect(args.db_path)
    conn.row_factory = sqlite3.Row
    try:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(users)")]
        if not cols:
            print("No users table found; nothing to do.")
            return 1
        placeholders = ",".join("?" * len(emails))
        rows = conn.execute(
            f"SELECT id, email, role, status FROM users WHERE lower(email) IN ({placeholders})",
            emails).fetchall()
        if not rows:
            print("No demo accounts found. Nothing changed.")
            return 0
        for row in rows:
            print(f"{'Would disable' if args.dry_run else 'Disabling'}: "
                  f"id={row['id']} email={row['email']} role={row['role']} status={row['status']}")
        if args.dry_run:
            print("Dry run only; nothing changed.")
            return 0
        bump = ", session_version=COALESCE(session_version,0)+1" if "session_version" in cols else ""
        conn.execute(
            f"UPDATE users SET status='blocked', password_hash='disabled-no-login'{bump} "
            f"WHERE lower(email) IN ({placeholders})", emails)
        conn.commit()
        print(f"Disabled {len(rows)} demo account(s). Existing sessions are invalidated.")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
