from sqlmodel import Session
from app.database.models import Country



class CountryRepo():

    @staticmethod
    def Create(session:Session, name:str, user_id:int, flag:str):
        pass

