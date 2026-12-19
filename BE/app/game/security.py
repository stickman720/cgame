import os, random
import bcrypt
from fastapi import Request, Depends, HTTPException
from itsdangerous import URLSafeSerializer, BadSignature
from sqlmodel import Session, select
from app.database.database import get_session
from app.game.tables import Profile

ser = URLSafeSerializer(os.getenv("SECRET_KEY", "dev-secret-change-me"))

def hash_pw(p): return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()

def new_uid(db):
    while True:
        u = str(random.randint(100000, 999999))
        if not db.exec(select(Profile).where(Profile.uid == u)).first(): return u

def profile_of(req: Request, db: Session):
    try: return db.get(Profile, ser.loads(req.cookies.get("sid", "")))
    except BadSignature: return None

def me(req: Request, db: Session = Depends(get_session)) -> Profile:
    p = profile_of(req, db)
    if not p: raise HTTPException(401, "وارد نشده‌اید")
    return p

def need(role):
    def dep(p: Profile = Depends(me)):
        if p.role != role: raise HTTPException(403, "دسترسی ندارید")
        return p
    return dep
