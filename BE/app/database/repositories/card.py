from sqlmodel import Session
from app.database.models import Card, CardHolder, CardEfect



class CardRepo():


    @staticmethod
    def Create(session:Session, _type:str, name:str, icon:str):
        pass


    @staticmethod
    def AddCardHolder(session:Session, city_id:int, card_id:int):
        pass


    @staticmethod
    def AddCardEfect(session:Session, type:str, card_id:int, numbric:int):
        pass