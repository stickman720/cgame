from app.config import Config; Config.init()

stat1 = """
ALTER TABLE city DROP COLUMN down_neighbor;
ALTER TABLE city DROP COLUMN left_neighbor;
ALTER TABLE city DROP COLUMN right_neighbor;
"""

stat = "DRO;"

import sqlite3
with sqlite3.connect("./DB.db") as con:
    cur = con.cursor()
    cur.execute(stat)
    con.commit()
    cur.close()
