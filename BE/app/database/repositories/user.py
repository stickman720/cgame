from sqlmodel import Session
from app.database.models import User



class UserRepo():

    @staticmethod
    def Create(session:Session, username:str, password_hash:str, email:str):
        usr = User(username=username, password_hash=password_hash, email=email)
        session.add(usr)
        session.commit()


    @staticmethod
    def Login(session:Session, username:str, password_hash:str):
        pass

    @staticmethod
    def Logout(session:Session, RToken:str):
        pass

    @staticmethod
    def ChangePassword(session:Session, username:str, password_hash:str):
        pass

    @staticmethod
    def GetUserByMail(session:Session, email:str):
        pass



