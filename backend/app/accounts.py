"""Account validation, password hashing, and initial-administrator creation."""

from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints
from pwdlib import PasswordHash

Username = Annotated[str, StringConstraints(
    strip_whitespace=True, to_lower=True, min_length=3, max_length=32,
    pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]*$",
)]


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: Username
    password: SecretStr = Field(min_length=1, max_length=128)


class NewUser(Credentials):
    password: SecretStr = Field(min_length=10, max_length=128)


password_hash = PasswordHash.recommended()
# Verify against a real hash even for unknown usernames.
dummy_hash = password_hash.hash("unused-account-timing-placeholder")


def account_document(credentials: NewUser, role: str) -> dict:
    return {
        "username": credentials.username,
        "password_hash": password_hash.hash(credentials.password.get_secret_value()),
        "role": role,
        "created_at": datetime.now(timezone.utc),
    }


def public_user(user: dict) -> dict:
    return {"id": str(user["_id"]), "username": user["username"], "role": user["role"]}
