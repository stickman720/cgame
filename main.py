import os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "BE"))        # so "from app...." works from the project root

from app.config import Config
Config.init()
# .env may hold a plain file path (./DB.db): turn it into a SQLAlchemy URL
if "://" not in (Config.DB_URL or ""):
    Config.DB_URL = "sqlite:///" + (Config.DB_URL or "DB.db")

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.game.setup import init_db
from FE.front_router import router as fr
from BE.backend_router import router as br

init_db()
app = FastAPI()
app.mount("/static", StaticFiles(directory=os.path.join(ROOT, "FE", "static")), name="static")
app.include_router(fr)
app.include_router(br)
