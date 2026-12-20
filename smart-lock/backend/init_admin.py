"""
CLI cu bo de lap tai khoan admin dau tien.
KHONG hardcode mat khau trong ma nguon.
"""
import getpass
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app import auth, crud


def main():
    db = SessionLocal()
    try:
        username = input("Nhap ten dang nhap admin: ").strip()
        if not username:
            print("Ten dang nhap khong duoc de trong.")
            return
        password = getpass.getpass("Nhap mat khau admin: ")
        if len(password) < 6:
            print("Mat khau phai it nhat 6 ki tu.")
            return
        existing = crud.get_user(db, username)
        if existing:
            print(f"Tai khoan '{username}' da ton tai.")
            return
        password_hash = auth.hash_password(password)
        user = crud.create_user(db, username, password_hash, role="admin")
        print(f"Da tao admin: id={user.id} username={user.username}")
    finally:
        db.close()


if __name__ == "__main__":
    main()