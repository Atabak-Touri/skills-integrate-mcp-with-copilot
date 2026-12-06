"""Add a teacher account to the local, ignored teachers.json file."""

import json
from getpass import getpass
from pathlib import Path

from .auth import hash_password, load_teacher_accounts

TEACHERS_FILE = Path(__file__).with_name("teachers.json")


def main() -> None:
    username = input("Teacher username: ").strip()
    if not username:
        raise SystemExit("Username cannot be empty.")

    try:
        accounts = load_teacher_accounts(TEACHERS_FILE)
    except FileNotFoundError:
        accounts = []

    if any(account["username"] == username for account in accounts):
        raise SystemExit(f"Teacher account {username!r} already exists.")

    password = getpass("Teacher password (at least 12 characters): ")
    if len(password) < 12:
        raise SystemExit("Password must be at least 12 characters.")
    if password != getpass("Confirm password: "):
        raise SystemExit("Passwords do not match.")

    accounts.append({"username": username, "password_hash": hash_password(password)})
    TEACHERS_FILE.write_text(
        json.dumps(accounts, indent=2) + "\n", encoding="utf-8"
    )
    TEACHERS_FILE.chmod(0o600)
    print(f"Added teacher account {username!r}.")


if __name__ == "__main__":
    main()
