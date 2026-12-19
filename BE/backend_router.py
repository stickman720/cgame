from fastapi import APIRouter, Response, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select
import bcrypt
from app.database.database import get_session
from app.database.models import User, Building
from app.game.tables import Profile, Tile
from app.game.world import SEED, DIRS, water, around, spawn
from app.game.security import ser, hash_pw, new_uid, need

router = APIRouter()


class Cred(BaseModel):
    username: str
    password: str

class Build(BaseModel):
    q: int
    r: int
    building_id: int


def session_for(resp: Response, p: Profile):
    resp.set_cookie("sid", ser.dumps(p.user_id), httponly=True, samesite="lax", max_age=60 * 60 * 24 * 30)
    return {"role": p.role}

def buildings(db): return [{"id": b.id, "name": b.name, "icon": b.icon, "type": b.type} for b in db.exec(select(Building)).all()]


# ---------- auth ----------
@router.post("/api/login")
def login(c: Cred, resp: Response, db: Session = Depends(get_session)):
    u = db.exec(select(User).where(User.username == c.username.strip())).first()
    p = u and db.get(Profile, u.id)
    if not p or not bcrypt.checkpw(c.password.encode(), u.password_hash.encode()):
        raise HTTPException(400, "نام کاربری یا رمز عبور اشتباه است")
    return session_for(resp, p)

@router.post("/api/register")
def register(c: Cred, resp: Response, db: Session = Depends(get_session)):
    name = c.username.strip()
    if not (3 <= len(name) <= 20) or not name.replace("_", "").isalnum() or not name.isascii():
        raise HTTPException(400, "نام کاربری ۳ تا ۲۰ حرف انگلیسی/عدد/_ باشد")
    if len(c.password) < 4: raise HTTPException(400, "رمز عبور حداقل ۴ کاراکتر باشد")
    if db.exec(select(User).where(User.username == name)).first(): raise HTTPException(400, "این نام کاربری گرفته شده")
    q, r = spawn(db)
    u = User(username=name, password_hash=hash_pw(c.password), email=f"{name}@game.local")
    db.add(u); db.commit(); db.refresh(u)
    p = Profile(user_id=u.id, uid=new_uid(db), name=name, city_q=q, city_r=r)
    db.add(p)
    for a, b in [(0, 0)] + DIRS: db.add(Tile(q=q + a, r=r + b, owner_id=u.id))
    db.commit()
    return session_for(resp, p)

@router.post("/api/logout")
def logout(resp: Response):
    resp.delete_cookie("sid"); return {"ok": True}


# ---------- user game ----------
@router.get("/api/game/state")
def state(p: Profile = Depends(need("user")), db: Session = Depends(get_session)):
    tiles = db.exec(select(Tile)).all()
    vis = {c for t in tiles if t.owner_id == p.user_id for c in around(t.q, t.r, 2)}
    profs = {x.user_id: x for x in db.exec(select(Profile)).all()}
    seen = [t for t in tiles if (t.q, t.r) in vis]
    players = {int(profs[t.owner_id].uid): profs[t.owner_id].name for t in seen}
    cities = [[x.city_q, x.city_r, int(x.uid)] for x in profs.values() if (x.city_q, x.city_r) in vis]
    return {"seed": SEED, "me": {"uid": int(p.uid), "name": p.name, "city": [p.city_q, p.city_r]},
            "tiles": [[t.q, t.r, int(profs[t.owner_id].uid), t.building_id] for t in seen],
            "players": players, "cities": cities, "buildings": buildings(db)}

@router.post("/api/game/build")
def build(b: Build, p: Profile = Depends(need("user")), db: Session = Depends(get_session)):
    t = db.get(Tile, (b.q, b.r))
    if not t or t.owner_id != p.user_id: raise HTTPException(400, "ساختمان باید داخل مرز خودت ساخته شود")
    if (b.q, b.r) == (p.city_q, p.city_r): raise HTTPException(400, "مرکز شهر جای ساختمان نیست")
    if t.building_id is not None: raise HTTPException(400, "این خانه ساختمان دارد")
    if not db.get(Building, b.building_id): raise HTTPException(404, "ساختمان پیدا نشد")
    t.building_id = b.building_id; db.add(t)
    for a, c in DIRS:                                   # neighbors join the border
        q2, r2 = b.q + a, b.r + c
        if not water(q2, r2) and not db.get(Tile, (q2, r2)): db.add(Tile(q=q2, r=r2, owner_id=p.user_id))
    db.commit()
    return {"ok": True}


# ---------- admin ----------
@router.get("/api/admin/users")
def admin_users(_: Profile = Depends(need("admin")), db: Session = Depends(get_session)):
    count = {}
    for t in db.exec(select(Tile)).all(): count[t.owner_id] = count.get(t.owner_id, 0) + 1
    rows = db.exec(select(User, Profile).where(User.id == Profile.user_id)).all()
    return [{"uid": int(p.uid), "username": u.username, "name": p.name, "role": p.role,
             "hexes": count.get(u.id, 0), "city": [p.city_q, p.city_r] if p.city_q is not None else None} for u, p in rows]

@router.get("/api/admin/map")
def admin_map(_: Profile = Depends(need("admin")), db: Session = Depends(get_session)):
    profs = {x.user_id: x for x in db.exec(select(Profile)).all()}
    return {"seed": SEED, "tiles": [[t.q, t.r, int(profs[t.owner_id].uid), t.building_id] for t in db.exec(select(Tile)).all()],
            "players": {int(x.uid): x.name for x in profs.values()},
            "cities": [[x.city_q, x.city_r, int(x.uid)] for x in profs.values() if x.city_q is not None], "buildings": buildings(db)}
