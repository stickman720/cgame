from fastapi import APIRouter, Response, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select
import bcrypt
import os
from app.database.database import get_session
from app.database.models import (
    User, Country, City, Building, BuildingHolder, Inventory, Item, CardHolder, Card,
)
from app.game.tables import Profile, Tile
from app.game.world import SEED, DIRS, water, around, spawn
from app.game.security import create_access_token, hash_pw, new_uid, need

router = APIRouter()


class Cred(BaseModel):
    username: str
    password: str


class AddBuilding(BaseModel):
    building_id: int
    amount: int = 1


def session_for(resp: Response, profile: Profile):
    resp.set_cookie(
        "access_token", create_access_token(profile.user_id), httponly=True,
        samesite="lax", secure=os.getenv("COOKIE_SECURE", "0") == "1",
        max_age=60 * 60 * 24 * 30, path="/",
    )
    return {"role": profile.role}


def buildings(db):
    return [{"id": b.id, "name": b.name, "icon": b.icon, "type": b.type}
            for b in db.exec(select(Building)).all()]


def _create_city(db, q: int, r: int, country: Country, name: str | None = None):
    city = City(name=name or f"شهر {q},{r}", country_id=country.id)
    db.add(city)
    db.flush()
    db.add(Tile(q=q, r=r, city_id=city.id))
    return city


def _country_owner_id(country: Country):
    return country.owner_id if country.owner_id is not None else country.user_id


# ---------- auth ----------
@router.post("/api/login")
def login(credentials: Cred, response: Response, db: Session = Depends(get_session)):
    user = db.exec(select(User).where(User.username == credentials.username.strip())).first()
    profile = user and db.get(Profile, user.id)
    if not profile or not bcrypt.checkpw(credentials.password.encode(), user.password_hash.encode()):
        raise HTTPException(400, "نام کاربری یا رمز عبور اشتباه است")
    return session_for(response, profile)


@router.post("/api/register")
def register(credentials: Cred, response: Response, db: Session = Depends(get_session)):
    name = credentials.username.strip()
    if not (3 <= len(name) <= 20) or not name.replace("_", "").isalnum() or not name.isascii():
        raise HTTPException(400, "نام کاربری ۳ تا ۲۰ حرف انگلیسی/عدد/_ باشد")
    if len(credentials.password) < 4:
        raise HTTPException(400, "رمز عبور حداقل ۴ کاراکتر باشد")
    if db.exec(select(User).where(User.username == name)).first():
        raise HTTPException(400, "این نام کاربری گرفته شده")

    q, r = spawn(db)
    user = User(username=name, password_hash=hash_pw(credentials.password), email=f"{name}@game.local")
    db.add(user)
    db.flush()
    profile = Profile(user_id=user.id, uid=new_uid(db), name=name, city_q=q, city_r=r)
    country = Country(user_id=user.id, owner_id=user.id, name=name, flag="")
    db.add(profile)
    db.add(country)
    db.flush()
    for dq, dr in [(0, 0)] + DIRS:
        _create_city(db, q + dq, r + dr, country)
    db.commit()
    return session_for(response, profile)


@router.post("/api/logout")
def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    return {"ok": True}


# ---------- map and city API ----------
@router.get("/api/game/state")
def state(profile: Profile = Depends(need("user")), db: Session = Depends(get_session)):
    tiles = db.exec(select(Tile)).all()
    cities = {city.id: city for city in db.exec(select(City)).all()}
    countries = {country.id: country for country in db.exec(select(Country)).all()}
    profiles = {item.user_id: item for item in db.exec(select(Profile)).all()}

    owned_coords = set()
    for tile in tiles:
        city = cities.get(tile.city_id)
        country = countries.get(city.country_id) if city else None
        if country and _country_owner_id(country) == profile.user_id:
            owned_coords.add((tile.q, tile.r))
    visible = {coord for q, r in owned_coords for coord in around(q, r, 2)}

    seen = [tile for tile in tiles if (tile.q, tile.r) in visible]
    players = {}
    rows = []
    for tile in seen:
        city = cities[tile.city_id]
        country = countries[city.country_id]
        owner_id = _country_owner_id(country)
        owner_profile = profiles.get(owner_id)
        if owner_profile:
            players[int(owner_profile.uid)] = owner_profile.name
            owner_uid = int(owner_profile.uid)
        else:
            owner_uid = 0
        rows.append([tile.q, tile.r, owner_uid, city.id])

    return {
        "seed": SEED,
        "me": {"uid": int(profile.uid), "name": profile.name, "city": [profile.city_q, profile.city_r]},
        "tiles": rows,
        "players": players,
        "buildings": buildings(db),
    }


@router.get("/api/cities/{city_id}")
def get_city(city_id: int, profile: Profile = Depends(need("user")), db: Session = Depends(get_session)):
    city = db.get(City, city_id)
    if not city:
        raise HTTPException(404, "شهر پیدا نشد")
    country = db.get(Country, city.country_id)
    if not country:
        raise HTTPException(404, "کشور مالک شهر پیدا نشد")
    tile = db.exec(select(Tile).where(Tile.city_id == city.id)).first()
    owner_id = _country_owner_id(country)
    owner_profile = db.get(Profile, owner_id)

    held_buildings = db.exec(select(BuildingHolder, Building).join(Building, Building.id == BuildingHolder.building_id)
                             .where(BuildingHolder.city_id == city.id)).all()
    inventory = db.exec(select(Inventory, Item).join(Item, Item.id == Inventory.item_id)
                        .where(Inventory.city_id == city.id)).all()
    held_cards = db.exec(select(CardHolder, Card).join(Card, Card.id == CardHolder.card_id)
                         .where(CardHolder.city_id == city.id)).all()

    return {
        "id": city.id,
        "name": city.name,
        "coordinates": [tile.q, tile.r] if tile else None,
        "country": {"id": country.id, "name": country.name, "owner_uid": int(owner_profile.uid) if owner_profile else None},
        "is_owner": owner_id == profile.user_id,
        "building_count": city.building_count,
        "card_count": city.card_count,
        "buildings": [{"id": holder.building_id, "name": building.name, "icon": building.icon,
                       "type": building.type, "amount": holder.amount} for holder, building in held_buildings],
        "inventory": [{"item_id": holder.item_id, "name": item.name, "type": item.type,
                       "quantity": holder.quantity} for holder, item in inventory],
        "cards": [{"card_id": holder.card_id, "name": card.name, "type": card.type,
                   "amount": holder.amount} for holder, card in held_cards],
        "available_buildings": buildings(db),
    }


@router.post("/api/cities/{city_id}/buildings")
def add_city_building(city_id: int, body: AddBuilding,
                      profile: Profile = Depends(need("user")), db: Session = Depends(get_session)):
    city = db.get(City, city_id)
    if not city:
        raise HTTPException(404, "شهر پیدا نشد")
    country = db.get(Country, city.country_id)
    if not country or _country_owner_id(country) != profile.user_id:
        raise HTTPException(403, "این شهر متعلق به کشور شما نیست")
    if body.amount < 1:
        raise HTTPException(400, "تعداد باید حداقل یک باشد")
    building = db.get(Building, body.building_id)
    if not building:
        raise HTTPException(404, "ساختمان پیدا نشد")

    holder = db.exec(select(BuildingHolder).where(
        BuildingHolder.city_id == city_id,
        BuildingHolder.building_id == body.building_id,
    )).first()
    if holder:
        holder.amount += body.amount
    else:
        holder = BuildingHolder(city_id=city_id, building_id=body.building_id, amount=body.amount)
        db.add(holder)
    city.building_count += body.amount
    db.add(city)
    db.commit()
    return {"ok": True, "city_id": city_id, "building_id": body.building_id, "amount": holder.amount}


# This endpoint is the single place where a new claimed hex becomes a City.
class ClaimTile(BaseModel):
    q: int
    r: int
    country_id: int


@router.post("/api/tiles/claim")
def claim_tile(body: ClaimTile, profile: Profile = Depends(need("user")), db: Session = Depends(get_session)):
    country = db.get(Country, body.country_id)
    if not country or _country_owner_id(country) != profile.user_id:
        raise HTTPException(403, "کشور متعلق به شما نیست")
    if water(body.q, body.r):
        raise HTTPException(400, "این مختصات روی آب قرار دارد")
    if db.get(Tile, (body.q, body.r)):
        raise HTTPException(409, "این هگز قبلاً تصاحب شده است")
    adjacent = False
    for dq, dr in DIRS:
        neighbor = db.get(Tile, (body.q + dq, body.r + dr))
        if neighbor:
            neighbor_city = db.get(City, neighbor.city_id)
            if neighbor_city and neighbor_city.country_id == country.id:
                adjacent = True
                break
    if not adjacent:
        raise HTTPException(400, "هگز باید با یکی از شهرهای کشور شما همسایه باشد")
    city = _create_city(db, body.q, body.r, country)
    db.commit()
    db.refresh(city)
    return {"ok": True, "city_id": city.id}


# ---------- admin ----------
@router.get("/api/admin/users")
def admin_users(_: Profile = Depends(need("admin")), db: Session = Depends(get_session)):
    counts = {}
    for tile in db.exec(select(Tile)).all():
        city = db.get(City, tile.city_id)
        country = db.get(Country, city.country_id) if city else None
        if country:
            owner_id = _country_owner_id(country)
            counts[owner_id] = counts.get(owner_id, 0) + 1
    rows = db.exec(select(User, Profile).where(User.id == Profile.user_id)).all()
    return [{"uid": int(p.uid), "username": u.username, "name": p.name, "role": p.role,
             "hexes": counts.get(u.id, 0), "city": [p.city_q, p.city_r] if p.city_q is not None else None}
            for u, p in rows]


@router.get("/api/admin/map")
def admin_map(_: Profile = Depends(need("admin")), db: Session = Depends(get_session)):
    profiles = {item.user_id: item for item in db.exec(select(Profile)).all()}
    countries = {item.id: item for item in db.exec(select(Country)).all()}
    cities = {item.id: item for item in db.exec(select(City)).all()}
    rows = []
    for tile in db.exec(select(Tile)).all():
        city = cities[tile.city_id]
        country = countries[city.country_id]
        owner = profiles.get(_country_owner_id(country))
        rows.append([tile.q, tile.r, int(owner.uid) if owner else 0, city.id])
    return {"seed": SEED, "tiles": rows,
            "players": {int(item.uid): item.name for item in profiles.values()},
            "buildings": buildings(db)}
