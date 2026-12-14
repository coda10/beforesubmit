"""Opaque, revocable database-backed sessions and server-side permissions."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import secrets

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pymongo.errors import DuplicateKeyError

from app.accounts import Credentials, NewUser, account_document, dummy_hash, password_hash, public_user

COOKIE = "beforesubmit_session"
router = APIRouter(prefix="/api")


def token_hash(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def current_session(request: Request) -> dict:
    token = request.cookies.get(COOKIE, "")
    if not token or len(token) > 256:
        raise HTTPException(401, "Please sign in.")
    database = request.app.state.database
    session = database.sessions.find_one({
        "_id": token_hash(token), "expires_at": {"$gt": datetime.now(timezone.utc)},
    })
    if not session:
        raise HTTPException(401, "Please sign in.")
    # Always re-read the account: deletion revokes access even if a session
    # record survives, or a login races with administrator deletion.
    user = database.users.find_one({"_id": session["user_id"]})
    if not user:
        raise HTTPException(401, "Please sign in.")
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        csrf = request.headers.get("x-csrf-token", "")
        if not secrets.compare_digest(csrf.encode(), session["csrf_token"].encode()):
            raise HTTPException(403, "Refresh the page and try again.")
    return {"user": user, "session": session}


def administrator(context: dict = Depends(current_session)) -> dict:
    if context["user"]["role"] != "admin":
        raise HTTPException(403, "Administrator access required.")
    return context


def session_response(context: dict) -> dict:
    return {"user": public_user(context["user"]), "csrf_token": context["session"]["csrf_token"]}


@router.post("/auth/login")
def login(credentials: Credentials, request: Request, response: Response):
    database = request.app.state.database
    now = datetime.now(timezone.utc)
    attempt_key = token_hash(f"{request.client.host if request.client else 'local'}:{credentials.username}")
    database.login_attempts.delete_one({"_id": attempt_key, "expires_at": {"$lte": now}})
    attempts = database.login_attempts.find_one({"_id": attempt_key})
    if attempts and attempts["count"] >= 10:
        raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")
    user = database.users.find_one({"username": credentials.username})
    valid = password_hash.verify(
        credentials.password.get_secret_value(), user["password_hash"] if user else dummy_hash,
    )
    if not user or not valid:
        database.login_attempts.update_one(
            {"_id": attempt_key},
            {"$inc": {"count": 1}, "$setOnInsert": {"expires_at": now + timedelta(minutes=15)}},
            upsert=True,
        )
        raise HTTPException(401, "Incorrect username or password.")
    database.login_attempts.delete_one({"_id": attempt_key})
    previous = request.cookies.get(COOKIE)
    if previous:
        database.sessions.delete_one({"_id": token_hash(previous)})
    token = secrets.token_urlsafe(32)
    session = {
        "_id": token_hash(token),
        "user_id": user["_id"],
        "csrf_token": secrets.token_urlsafe(32),
        "expires_at": datetime.now(timezone.utc) + timedelta(hours=request.app.state.settings.session_hours),
    }
    database.sessions.insert_one(session)
    response.set_cookie(
        COOKIE, token, max_age=request.app.state.settings.session_hours * 3600,
        httponly=True, secure=request.app.state.settings.cookie_secure,
        samesite="strict", path="/api",
    )
    return session_response({"user": user, "session": session})


@router.get("/auth/me")
def me(context: dict = Depends(current_session)):
    return session_response(context)


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, context: dict = Depends(current_session)):
    request.app.state.database.sessions.delete_one({"_id": context["session"]["_id"]})
    response.delete_cookie(COOKIE, path="/api", httponly=True, samesite="strict",
                           secure=request.app.state.settings.cookie_secure)


@router.get("/admin/users")
def list_users(request: Request, context: dict = Depends(administrator)):
    return {"users": [public_user(user) for user in
                      request.app.state.database.users.find({"role": "user"}).sort("username", 1)]}


@router.post("/admin/users", status_code=201)
def create_user(credentials: NewUser, request: Request, context: dict = Depends(administrator)):
    user = account_document(credentials, "user")
    try:
        user["_id"] = request.app.state.database.users.insert_one(user).inserted_id
    except DuplicateKeyError:
        raise HTTPException(409, "That username is already taken.") from None
    return public_user(user)


@router.delete("/admin/users/{user_id}", status_code=204)
def delete_user(user_id: str, request: Request, context: dict = Depends(administrator)):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(404, "User not found.")
    database = request.app.state.database
    deleted = database.users.delete_one({"_id": ObjectId(user_id), "role": "user"})
    if not deleted.deleted_count:
        raise HTTPException(404, "User not found.")
    database.sessions.delete_many({"user_id": ObjectId(user_id)})
    database.checklists.delete_many({"owner_id": ObjectId(user_id)})
