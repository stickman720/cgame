from sqlmodel import Session
from app.database.models import BuildingActivityCard, BuildingHolder, BuildingActivityItem, Building



class BuildingRepo():



    @staticmethod
    def Create(session:Session, name:str, _type:str, icon:str):
        pass


    @staticmethod
    def AddBuildingActivityCard(session:Session, building_id:int, card_id:int, quantity:int, type:str):
        pass

    @staticmethod
    def AddBuildingActivityItem(session:Session, building_id:int, item_id:int, quantity:int, type:str):
        pass


    @staticmethod
    def AddBuildingHolder(session:Session, building_id:int, city_id:int, amount:int):
        pass

    