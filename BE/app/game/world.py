"""Infinite hex world. The noise here must stay identical to mkTerr() in FE/static/map.js."""
import math, random
from pathlib import Path
from fastapi import HTTPException
from sqlmodel import select
from app.game.tables import Tile, Profile

DIRS = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]
SEED_FILE = Path(__file__).resolve().parents[3] / "world_seed.txt"      # next to main.py
if SEED_FILE.exists():
    SEED = int(SEED_FILE.read_text())
else:
    SEED = random.randint(1, 10**9)
    SEED_FILE.write_text(str(SEED))
M = 0xFFFFFFFF


def imul(a, b): return ((a & M) * (b & M)) & M
def h(x, y, z):
    n = (imul(x, 374761393) + imul(y, 668265263) + imul(z, 1274126177)) & M
    n = imul(n ^ (n >> 13), 1274126177)
    n ^= n >> 16
    return n / 4294967296
def vn(x, y, z):
    xi, yi = math.floor(x), math.floor(y); xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b, c, d = h(xi, yi, z), h(xi + 1, yi, z), h(xi, yi + 1, z), h(xi + 1, yi + 1, z)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v
def fbm(x, y, z): return (vn(x, y, z) + .5 * vn(x * 2, y * 2, z + 1) + .25 * vn(x * 4, y * 4, z + 2)) / 1.75
def terr(q, r):
    x, y = (q + r / 2) * .07, r * .0606
    e, m = fbm(x, y, SEED), fbm(x + 50, y + 50, SEED + 7)
    if e < .37: return "ocean"
    if e < .44: return "sea"
    if e > .68: return "mtn"
    if e > .6: return "hill"
    return "desert" if m < .36 else "forest" if m > .56 else "plain"
def water(q, r): return terr(q, r) in ("ocean", "sea")
def dist(a, b, c, d):
    x, y = a - c, b - d
    return (abs(x) + abs(y) + abs(x + y)) // 2
def around(q, r, n): return [(q + a, r + b) for a in range(-n, n + 1) for b in range(-n, n + 1) if dist(0, 0, a, b) <= n]


def spawn(db):
    """Random land spot, 6-10 hexes from an existing city, never touching other territory."""
    owned = {(t.q, t.r) for t in db.exec(select(Tile)).all()}
    cities = [(p.city_q, p.city_r) for p in db.exec(select(Profile)).all() if p.city_q is not None]
    base = random.choice(cities) if cities else (0, 0)
    min_d = 6 if cities else 0
    for t in range(8000):
        mx = (10 if cities else 6) + (t >> 3)
        dq, dr = random.randint(-mx, mx), random.randint(-mx, mx)
        if not min_d <= dist(0, 0, dq, dr) <= mx: continue
        q, r = base[0] + dq, base[1] + dr
        if water(q, r) or terr(q, r) == "mtn" or any(water(q + a, r + b) for a, b in DIRS): continue
        if any(c in owned for c in around(q, r, 3)): continue
        return q, r
    raise HTTPException(500, "جای مناسب برای اسپاون پیدا نشد")
