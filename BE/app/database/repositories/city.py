from sqlmodel import Session 



class CityRepo():
    

    @staticmethod
    def Create(session:Session, name:str, country_id:int, neighbors:list[int]):
        pass


