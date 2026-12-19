from sqlmodel import Session
from app.database.models import Item




class ItemRepo():

    @staticmethod
    def Create(session:Session, name:str, type:str):
        pass



