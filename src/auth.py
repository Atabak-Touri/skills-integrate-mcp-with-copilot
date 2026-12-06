"""Teacher account loading and password verification."""

import hashlib
import hmac
import json
import secrets
from pathlib import Path
from typing import TypedDict

PASSWORD_ITERATIONS = 600_000
MIN_PASSWORD_ITERATIONS = 100_000
MAX_PASSWORD_ITERATIONS = 2_000_000


class TeacherAccount(TypedDict):
    username: str
    password_hash: str


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return (
        f"pbkdf2_sha256${PASSWORD_ITERATIONS}"
        f"${salt.hex()}${password_hash.hex()}"
    )


def _parse_password_hash(encoded_hash: str) -> tuple[int, bytes, bytes]:
    try:
        algorithm, raw_iterations, raw_salt, raw_hash = encoded_hash.split("$")
        iterations = int(raw_iterations)
        salt = bytes.fromhex(raw_salt)
        expected_hash = bytes.fromhex(raw_hash)
    except (ValueError, TypeError) as error:
        raise ValueError("A teacher account has an invalid password hash.") from error

    if (
        algorithm != "pbkdf2_sha256"
        or not MIN_PASSWORD_ITERATIONS <= iterations <= MAX_PASSWORD_ITERATIONS
        or len(salt) < 16
        or len(expected_hash) != hashlib.sha256().digest_size
    ):
        raise ValueError("A teacher account has an invalid password hash.")

    return iterations, salt, expected_hash


def verify_password(password: str, encoded_hash: str) -> bool:
    iterations, salt, expected_hash = _parse_password_hash(encoded_hash)
    actual_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(actual_hash, expected_hash)


def load_teacher_accounts(path: Path) -> list[TeacherAccount]:
    try:
        raw_accounts = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise FileNotFoundError(
            "Teacher accounts are not configured. Run "
            "`python -m src.create_teacher` to add one."
        ) from error
    except json.JSONDecodeError as error:
        raise ValueError(f"{path.name} must contain valid JSON.") from error

    if not isinstance(raw_accounts, list):
        raise ValueError(f"{path.name} must contain a JSON array of teacher accounts.")

    accounts: list[TeacherAccount] = []
    usernames: set[str] = set()
    for account in raw_accounts:
        if (
            not isinstance(account, dict)
            or not isinstance(account.get("username"), str)
            or not account["username"].strip()
            or not isinstance(account.get("password_hash"), str)
        ):
            raise ValueError(
                f"{path.name} entries must include a username and password_hash."
            )

        username = account["username"].strip()
        if username in usernames:
            raise ValueError(f"{path.name} contains duplicate usernames.")

        _parse_password_hash(account["password_hash"])
        usernames.add(username)
        accounts.append(
            {"username": username, "password_hash": account["password_hash"]}
        )

    return accounts
