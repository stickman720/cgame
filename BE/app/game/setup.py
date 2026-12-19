from sqlmodel import SQLModel, Session, select
from app.database.database import engine
from app.database.models import User, Building
from app.game.tables import Profile, Tile
from app.game.security import hash_pw, new_uid


def init_db():
    SQLModel.metadata.create_all(engine, tables=[User.__table__, Building.__table__, Profile.__table__, Tile.__table__])
    with Session(engine) as db:
        if not db.exec(select(Profile).where(Profile.role == "admin")).first():       # admin / admin / admin
            u = db.exec(select(User).where(User.username == "admin")).first()
            if not u:
                u = User(username="admin", password_hash=hash_pw("admin"), email="admin@game.local")
                db.add(u); db.commit(); db.refresh(u)
            db.add(Profile(user_id=u.id, uid=new_uid(db), name="admin", role="admin"))
        if not db.exec(select(Building)).first():          # placeholders until the admin defines real buildings
            for i in range(3): db.add(Building(name=f"ساختمان نمونه {i + 1}", icon=i, type="test"))
        db.commit()
