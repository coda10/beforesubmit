"""One-time local administrator setup: python -m app.cli create-admin."""

import argparse
from getpass import getpass

from pydantic import ValidationError
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.accounts import NewUser, account_document
from app.config import Settings
from app.database import connect, ensure_indexes


def create_admin(database) -> bool:
    ensure_indexes(database)
    if database.users.find_one({"role": "admin"}):
        print("An administrator already exists. No changes made.")
        return False
    username = input("Admin username: ")
    password = getpass("Admin password (10-128 characters): ")
    confirmation = getpass("Confirm password: ")
    if password != confirmation:
        raise ValueError("Passwords do not match. No account created.")
    try:
        credentials = NewUser(username=username, password=password)
    except ValidationError:
        raise ValueError(
            "Use a 3-32 character username (letters, numbers, dots, underscores, or hyphens; "
            "start with a letter or number) and a 10-128 character password. No account created."
        ) from None
    try:
        database.users.insert_one(account_document(credentials, "admin"))
    except DuplicateKeyError:
        raise ValueError("An administrator or that username already exists. No account created.") from None
    print(f"Administrator '{credentials.username}' created.")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="BeforeSubmit account setup")
    parser.add_argument("command", choices=["create-admin"])
    parser.parse_args()
    settings = Settings()
    try:
        with connect(settings) as client:
            create_admin(client[settings.mongodb_database])
    except (ValueError, EOFError, KeyboardInterrupt) as error:
        print(str(error) or "Setup cancelled. No account created.")
        return 1
    except PyMongoError:
        print("Could not complete setup. Check the MongoDB connection and try again.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
