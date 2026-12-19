import sqlite3
from dotenv import load_dotenv
import os

load_dotenv()

tables = [
    """
    CREATE TABLE IF NOT EXISTS user (
        id INTEGER PRIMARY KEY,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS country (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        name TEXT NOT NULL UNIQUE,
        flag TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS city (
        id INTEGER PRIMARY KEY,
        name TEXT,
        country_id INTEGER NOT NULL,
        card_count INTEGER NOT NULL DEFAULT 0,
        building_count INTEGER NOT NULL DEFAULT 0,
        neighbors JSON DEFAULT '[]',
        FOREIGN KEY (country_id) REFERENCES country(id) ON DELETE CASCADE
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS item (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        type TEXT NOT NULL,
        icon TEXT NOT NULL
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY,
        item_id INTEGER NOT NULL,
        city_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (item_id) REFERENCES item(id) ON DELETE CASCADE,
        FOREIGN KEY (city_id) REFERENCES city(id) ON DELETE CASCADE
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS building (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        icon TEXT NOT NULL,
        type TEXT NOT NULL
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS building_holder (
        id INTEGER PRIMARY KEY,
        amount INTEGER NOT NULL DEFAULT 0,
        building_id INTEGER NOT NULL,
        city_id INTEGER NOT NULL,
        FOREIGN KEY (building_id) REFERENCES building(id) ON DELETE CASCADE,
        FOREIGN KEY (city_id) REFERENCES city(id) ON DELETE CASCADE
    );
    """,


    """
    CREATE TABLE IF NOT EXISTS building_activity_item (
        id INTEGER PRIMARY KEY,
        type TEXT NOT NULL,
        item_id INTEGER NOT NULL,
        building_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (item_id) REFERENCES item(id) ON DELETE CASCADE,
        FOREIGN KEY (building_id) REFERENCES building(id) ON DELETE CASCADE
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS card (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        type TEXT NOT NULL,
        icon TEXT NOT NULL
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS card_effect (
        id INTEGER PRIMARY KEY,
        card_id INTEGER NOT NULL,
        type TEXT NOT NULL,
        numeric INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (card_id) REFERENCES card(id) ON DELETE CASCADE
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS card_holder (
        id INTEGER PRIMARY KEY,
        city_id INTEGER NOT NULL,
        card_id INTEGER NOT NULL,
        amount INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (city_id) REFERENCES city(id) ON DELETE CASCADE,
        FOREIGN KEY (card_id) REFERENCES card(id) ON DELETE CASCADE
    );
    """,


    """
    CREATE TABLE IF NOT EXISTS building_activity_card (
        id INTEGER PRIMARY KEY,
        type TEXT NOT NULL,
        card_id INTEGER NOT NULL,
        building_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (card_id) REFERENCES card(id) ON DELETE CASCADE,
        FOREIGN KEY (building_id) REFERENCES building(id) ON DELETE CASCADE
    );
    """
]

with sqlite3.connect(os.getenv("DB_URL")) as conn:
    cur = conn.cursor()
    for table in tables:
        cur.execute(table)
    conn.commit()
    cur.close()