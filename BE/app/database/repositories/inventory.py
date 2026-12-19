from sqlmodel import Session
from app.database.models import Inventory




class InventoryRepo():

    @staticmethod
    def Create(session:Session, item_id:int, city_id:int, quantity:int):
        pass

