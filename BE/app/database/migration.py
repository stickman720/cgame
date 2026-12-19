"""SQLite schema bootstrap and legacy Tile migration.

Run from the project root after setting DB_URL in BE/.env.
"""
import os
import sqlite3
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv("DB_URL", "DB.db")
if DB_URL.startswith("sqlite:///"):
    DB_PATH = DB_URL.removeprefix("sqlite:///")
else:
    DB_PATH = DB_URL

TABLES = [
    """CREATE TABLE IF NOT EXISTS user (
        id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL, email TEXT UNIQUE
    )""",
    """CREATE TABLE IF NOT EXISTS profile (
        user_id INTEGER PRIMARY KEY, uid TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'user', city_q INTEGER, city_r INTEGER,
        FOREIGN KEY(user_id) REFERENCES user(id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS country (
        id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, name TEXT NOT NULL UNIQUE,
        flag TEXT NOT NULL DEFAULT '', owner_id INTEGER,
        FOREIGN KEY(user_id) REFERENCES user(id) ON DELETE CASCADE,
        FOREIGN KEY(owner_id) REFERENCES user(id)
    )""",
    """CREATE TABLE IF NOT EXISTS city (
        id INTEGER PRIMARY KEY, name TEXT, country_id INTEGER NOT NULL,
        card_count INTEGER NOT NULL DEFAULT 0, building_count INTEGER NOT NULL DEFAULT 0,
        city_relation JSON NOT NULL DEFAULT '[]',
        FOREIGN KEY(country_id) REFERENCES country(id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS item (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, type TEXT NOT NULL, icon TEXT NOT NULL DEFAULT ''
    )""",
    """CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, city_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY(item_id) REFERENCES item(id) ON DELETE CASCADE,
        FOREIGN KEY(city_id) REFERENCES city(id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS building (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, icon INTEGER NOT NULL DEFAULT 0, type TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS building_holder (
        id INTEGER PRIMARY KEY, amount INTEGER NOT NULL DEFAULT 0,
        building_id INTEGER NOT NULL, city_id INTEGER NOT NULL,
        FOREIGN KEY(building_id) REFERENCES building(id) ON DELETE CASCADE,
        FOREIGN KEY(city_id) REFERENCES city(id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS building_activity_item (
        id INTEGER PRIMARY KEY, type TEXT NOT NULL, item_id INTEGER NOT NULL,
        building_id INTEGER NOT NULL, quantity INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY(item_id) REFERENCES item(id) ON DELETE CASCADE,
        FOREIGN KEY(building_id) REFERENCES building(id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS card (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, type TEXT NOT NULL, icon TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS card_effect (
        id INTEGER PRIMARY KEY, card_id INTEGER NOT NULL, type TEXT NOT NULL,
        numeric INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY(card_id) REFERENCES card(id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS card_holder (
        id INTEGER PRIMARY KEY, city_id INTEGER NOT NULL, card_id INTEGER NOT NULL,
        amount INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY(city_id) REFERENCES city(id) ON DELETE CASCADE,
        FOREIGN KEY(card_id) REFERENCES card(id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS building_activity_card (
        id INTEGER PRIMARY KEY, type TEXT NOT NULL, card_id INTEGER NOT NULL,
        building_id INTEGER NOT NULL, quantity INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY(card_id) REFERENCES card(id) ON DELETE CASCADE,
        FOREIGN KEY(building_id) REFERENCES building(id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS tile (
        q INTEGER NOT NULL, r INTEGER NOT NULL, city_id INTEGER NOT NULL UNIQUE,
        PRIMARY KEY(q, r), FOREIGN KEY(city_id) REFERENCES city(id) ON DELETE CASCADE
    )""",
]


def columns(conn, table):
    return {row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')}


def migrate_legacy_tile(conn):
    cols = columns(conn, "tile")
    if not cols or "city_id" in cols:
        return
    if "owner_id" not in cols:
        raise RuntimeError("Unknown legacy tile schema; refusing to discard tile data")

    legacy_rows = conn.execute("SELECT q, r, owner_id, building_id FROM tile").fetchall() if "building_id" in cols else conn.execute("SELECT q, r, owner_id, NULL FROM tile").fetchall()
    conn.execute("ALTER TABLE tile RENAME TO tile_legacy_owner")
    conn.execute(TABLES[-1])

    country_by_user = {}
    for q, r, owner_id, building_id in legacy_rows:
        if owner_id not in country_by_user:
            country = conn.execute("SELECT id FROM country WHERE user_id = ? ORDER BY id LIMIT 1", (owner_id,)).fetchone()
            if country:
                country_id = country[0]
                conn.execute("UPDATE country SET owner_id = COALESCE(owner_id, ?) WHERE id = ?", (owner_id, country_id))
            else:
                username = conn.execute("SELECT username FROM user WHERE id = ?", (owner_id,)).fetchone()
                country_name = (username[0] if username else f"country-{owner_id}")
                # Avoid collisions if a country with this name already exists.
                base, suffix = country_name, 1
                while conn.execute("SELECT 1 FROM country WHERE name = ?", (country_name,)).fetchone():
                    country_name = f"{base}-{suffix}"; suffix += 1
                cur = conn.execute("INSERT INTO country(user_id, owner_id, name, flag) VALUES (?, ?, ?, '')", (owner_id, owner_id, country_name))
                country_id = cur.lastrowid
            country_by_user[owner_id] = country_id

        country_id = country_by_user[owner_id]
        cur = conn.execute("INSERT INTO city(name, country_id) VALUES (?, ?)", (f"شهر {q},{r}", country_id))
        city_id = cur.lastrowid
        conn.execute("INSERT INTO tile(q, r, city_id) VALUES (?, ?, ?)", (q, r, city_id))
        if building_id is not None:
            exists = conn.execute("SELECT 1 FROM building WHERE id = ?", (building_id,)).fetchone()
            if exists:
                conn.execute("INSERT INTO building_holder(amount, building_id, city_id) VALUES (1, ?, ?)", (building_id, city_id))
                conn.execute("UPDATE city SET building_count = 1 WHERE id = ?", (city_id,))

    conn.execute("DROP TABLE tile_legacy_owner")


def migrate_columns(conn):
    country_cols = columns(conn, "country")
    if "owner_id" not in country_cols:
        conn.execute("ALTER TABLE country ADD COLUMN owner_id INTEGER REFERENCES user(id)")
    city_cols = columns(conn, "city")
    if "city_relation" not in city_cols and "neighbors" in city_cols:
        conn.execute("ALTER TABLE city RENAME COLUMN neighbors TO city_relation")
    elif "city_relation" not in city_cols:
        conn.execute("ALTER TABLE city ADD COLUMN city_relation JSON NOT NULL DEFAULT '[]'")
    item_cols = columns(conn, "item")
    if "icon" not in item_cols:
        conn.execute("ALTER TABLE item ADD COLUMN icon TEXT NOT NULL DEFAULT ''")


def main():
    if not DB_PATH:
        raise RuntimeError("DB_URL is not configured")
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        for statement in TABLES:
            conn.execute(statement)
        migrate_columns(conn)
        migrate_legacy_tile(conn)
        conn.execute("CREATE INDEX IF NOT EXISTS ix_tile_city_id ON tile(city_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS ix_city_country_id ON city(country_id)")
        conn.commit()


if __name__ == "__main__":
    main()
