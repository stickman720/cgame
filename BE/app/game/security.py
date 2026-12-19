import os
import random
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Request, Depends, HTTPException
from sqlmodel import Session, select
from app.database.database import get_session
from app.game.tables import Profile

JWT_SECRET = os.getenv("SECRET_KEY", "dev-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_DAYS = 30


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(days=JWT_EXPIRE_DAYS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def hash_pw(password: str) -> str:
    import bcrypt
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def new_uid(db):
    while True:
        uid = str(random.randint(100000, 999999))
        if not db.exec(select(Profile).where(Profile.uid == uid)).first():
            return uid


def _token_from_request(req: Request):
    auth = req.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return req.cookies.get("access_token", "")


def profile_of(req: Request, db: Session):
    token = _token_from_request(req)
    if not token:
        return None
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = int(payload["sub"])
        return db.get(Profile, user_id)
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        return None


def me(req: Request, db: Session = Depends(get_session)) -> Profile:
    profile = profile_of(req, db)
    if not profile:
        raise HTTPException(401, "وارد نشده‌اید")
    return profile


def need(role):
    def dep(profile: Profile = Depends(me)):
        if profile.role != role:
            raise HTTPException(403, "دسترسی ندارید")
        return profile
    return dep
