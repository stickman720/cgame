from pathlib import Path
from fastapi import APIRouter, Request, Depends
from fastapi.responses import FileResponse, RedirectResponse
from sqlmodel import Session
from app.database.database import get_session
from app.game.security import profile_of

router = APIRouter()
STATIC = Path(__file__).resolve().parent / "static"          # login / play / admin pages + map.js


def page(name, role):
    def view(req: Request, db: Session = Depends(get_session)):
        p = profile_of(req, db)
        if name == "login" and p: return RedirectResponse("/admin" if p.role == "admin" else "/play")
        if name != "login" and (not p or p.role != role): return RedirectResponse("/")
        return FileResponse(STATIC / f"{name}.html")
    return view

router.get("/")(page("login", None))
router.get("/play")(page("play", "user"))
router.get("/admin")(page("admin", "admin"))
