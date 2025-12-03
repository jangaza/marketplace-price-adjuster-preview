import sqlite3


class Database:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path)
        # self.create_tables()
        


    #todo copy from create_tables.py
    # def create_tables(self):
    #     self.conn.execute("""
    #         CREATE TABLE IF NOT EXISTS users (
    #             id INTEGER PRIMARY KEY,
    #             name TEXT NOT NULL
    #         )
    #     """)
        


    #todo
    # def add_user(self, name: str) -> int:
    #     cursor = self.conn.execute("INSERT INTO users (name) VALUES (?)", (name,))
    #     self.conn.commit()
    #     return cursor.lastrowid
        
    # def get_user(self, user_id: int) -> User | None:
    #     cursor = self.conn.execute("SELECT id, name FROM users WHERE id = ?", (user_id,))
    #     row = cursor.fetchone()
    #     return User(id=row[0], name=row[1]) if row else None