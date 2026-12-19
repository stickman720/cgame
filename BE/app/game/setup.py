from sqlmodel import SQLModel, Session, select
from app.database.database import engine
from app.database.migration import main as run_migrations
# Import all models so SQLModel registers every table and foreign key.
from app.database.models import (
    User, Country, City, Item, Inventory, Building, BuildingActivityItem,
    BuildingActivityCard, BuildingHolder, Card, CardEfect, CardHolder,
)
from app.game.tables import Profile, Tile
from app.game.security import hash_pw, new_uid


def init_db():
    # Apply the SQLite migration first so legacy tile(owner_id) databases are converted.
    run_migrations()
    SQLModel.metadata.create_all(engine)
    with Session(engine) as db:
        if not db.exec(select(Profile).where(Profile.role == "admin")).first():
            user = db.exec(select(User).where(User.username == "admin")).first()
            if not user:
                user = User(username="admin", password_hash=hash_pw("admin"), email="admin@game.local")
                db.add(user)
                db.commit()
                db.refresh(user)
            db.add(Profile(user_id=user.id, uid=new_uid(db), name="admin", role="admin"))
        if not db.exec(select(Building)).first():
            for i in range(3):
                db.add(Building(name=f"ساختمان نمونه {i + 1}", icon=i, type="test"))
        db.commit()
