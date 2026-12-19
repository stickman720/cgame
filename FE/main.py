from ursina import *
from PIL import Image, ImageDraw
from dataclasses import dataclass, field
from pathlib import Path
import sqlite3
import math
import random


# =========================================================
# Configuration
# =========================================================

MAP_WIDTH = 2048
MAP_HEIGHT = 2048

HEX_PIXEL_RADIUS = 12
CITY_PIXEL_RADIUS = 4
LINE_WIDTH = 2

TERRITORY_RADIUS = 2       # center + two rings = 19 cities
PLACEMENT_ATTEMPTS = 5000

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "HexDB.db"
MAP_PATH = BASE_DIR / "hex_map.png"

PLAYER_COLORS = [
    (220, 60, 60),
    (50, 120, 230),
    (40, 180, 100),
    (230, 170, 40),
    (160, 80, 210),
    (30, 180, 180),
    (220, 100, 160),
    (110, 110, 220),
    (190, 120, 60),
]

# Axial neighbor directions: exact six neighbors.
DIRECTIONS = [
    (1, 0),
    (1, -1),
    (0, -1),
    (-1, 0),
    (-1, 1),
    (0, 1),
]


# =========================================================
# Hex helpers
# =========================================================

def hex_distance(a, b):
    dq = a[0] - b[0]
    dr = a[1] - b[1]
    return max(abs(dq), abs(dr), abs(dq + dr))


def make_territory_cells(center):
    """Return the 19 axial cells in a radius-2 hex."""
    cq, cr = center
    cells = set()

    for dq in range(-TERRITORY_RADIUS, TERRITORY_RADIUS + 1):
        for dr in range(-TERRITORY_RADIUS, TERRITORY_RADIUS + 1):
            if max(abs(dq), abs(dr), abs(dq + dr)) <= TERRITORY_RADIUS:
                cells.add((cq + dq, cr + dr))

    return cells


def axial_to_pixel(q, r, size):
    """Pointy-top axial coordinates to pixel coordinates."""
    x = size * math.sqrt(3) * (q + r / 2)
    y = size * 1.5 * r
    return x, y


# =========================================================
# Database
# =========================================================

class MapDatabase:

    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS territory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id INTEGER NOT NULL,
            center_q INTEGER NOT NULL,
            center_r INTEGER NOT NULL,
            UNIQUE(center_q, center_r)
        );

        CREATE TABLE IF NOT EXISTS city (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            x INTEGER NOT NULL,
            y INTEGER NOT NULL,
            neighbor_count INTEGER NOT NULL DEFAULT 0
                CHECK(neighbor_count BETWEEN 0 AND 6),
            player_id INTEGER NOT NULL,
            territory_id INTEGER NOT NULL
                REFERENCES territory(id) ON DELETE CASCADE,
            UNIQUE(x, y)
        );

        CREATE TABLE IF NOT EXISTS city_relation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city1 INTEGER NOT NULL REFERENCES city(id) ON DELETE CASCADE,
            city2 INTEGER NOT NULL REFERENCES city(id) ON DELETE CASCADE,
            CHECK(city1 < city2),
            UNIQUE(city1, city2)
        );

        CREATE INDEX IF NOT EXISTS idx_city_player
            ON city(player_id);

        CREATE INDEX IF NOT EXISTS idx_city_territory
            ON city(territory_id);

        CREATE INDEX IF NOT EXISTS idx_city_relation_city1
            ON city_relation(city1);

        CREATE INDEX IF NOT EXISTS idx_city_relation_city2
            ON city_relation(city2);
        """)
        self.conn.commit()

    def get_cities(self):
        return self.conn.execute("""
            SELECT id, x, y, neighbor_count, player_id, territory_id
            FROM city
        """).fetchall()

    def get_relations(self):
        return self.conn.execute("""
            SELECT city1, city2 FROM city_relation
        """).fetchall()

    def get_city_details(self, city_id):
        city = self.conn.execute("""
            SELECT id, x, y, neighbor_count, player_id, territory_id
            FROM city
            WHERE id = ?
        """, (city_id,)).fetchone()

        if city is None:
            return None, []

        neighbors = self.conn.execute("""
            SELECT c.id, c.x, c.y, c.player_id
            FROM city_relation r
            JOIN city c
              ON c.id = CASE
                    WHEN r.city1 = ? THEN r.city2
                    ELSE r.city1
                 END
            WHERE r.city1 = ? OR r.city2 = ?
            ORDER BY c.id
        """, (city_id, city_id, city_id)).fetchall()

        return city, neighbors

    def get_territories(self):
        return self.conn.execute("""
            SELECT id, player_id, center_q, center_r
            FROM territory
            ORDER BY id
        """).fetchall()

    def occupied_coordinates(self):
        return {
            (row["x"], row["y"])
            for row in self.conn.execute("SELECT x, y FROM city")
        }

    def next_player_id(self):
        row = self.conn.execute("""
            SELECT COALESCE(MAX(player_id), 0) + 1 AS n
            FROM territory
        """).fetchone()
        return row["n"]

    def add_territory(self, player_id, center):
        cur = self.conn.execute("""
            INSERT INTO territory(player_id, center_q, center_r)
            VALUES (?, ?, ?)
        """, (player_id, center[0], center[1]))
        return cur.lastrowid

    def add_city(self, q, r, player_id, territory_id):
        cur = self.conn.execute("""
            INSERT INTO city(x, y, neighbor_count, player_id, territory_id)
            VALUES (?, ?, 0, ?, ?)
        """, (q, r, player_id, territory_id))
        return cur.lastrowid

    def cities_at(self, coordinates):
        if not coordinates:
            return []

        # Six-neighbor lookup is handled in Python using exact axial
        # coordinates; this method returns the current coordinate map.
        return {
            (row["x"], row["y"]): row["id"]
            for row in self.conn.execute("SELECT id, x, y FROM city")
        }

    def add_relation(self, city_a, city_b):
        a, b = sorted((city_a, city_b))
        cur = self.conn.execute("""
            INSERT OR IGNORE INTO city_relation(city1, city2)
            VALUES (?, ?)
        """, (a, b))

        if cur.rowcount:
            self.conn.execute("""
                UPDATE city
                SET neighbor_count = neighbor_count + 1
                WHERE id IN (?, ?)
            """, (a, b))

    def close(self):
        self.conn.commit()
        self.conn.close()


# =========================================================
# Six-direction territory growth
# =========================================================

class TerritoryGenerator:

    def __init__(self, db):
        self.db = db

    def candidate_centers(self):
        """
        Every existing territory proposes six possible neighbors:
        center + direction * 5.
        """
        candidates = set()

        for territory in self.db.get_territories():
            q = territory["center_q"]
            r = territory["center_r"]

            for dq, dr in DIRECTIONS:
                candidates.add((q + dq * 5, r + dr * 5))

        return list(candidates)

    def valid_center(self, center, occupied):
        cells = make_territory_cells(center)

        # No city cell may overlap an existing city.
        return cells.isdisjoint(occupied)

    def create_first_territory(self):
        # The first territory is centered at the axial origin.
        return self.create_territory((0, 0), player_id=1)

    def create_territory(self, center, player_id=None):
        occupied = self.db.occupied_coordinates()

        if not self.valid_center(center, occupied):
            return None

        if player_id is None:
            player_id = self.db.next_player_id()

        cells = make_territory_cells(center)

        try:
            self.db.conn.execute("BEGIN")

            territory_id = self.db.add_territory(player_id, center)

            city_ids = {}
            for q, r in sorted(cells):
                city_ids[(q, r)] = self.db.add_city(
                    q, r, player_id, territory_id
                )

            # Build relations by checking the six exact axial neighbors.
            # Only add each undirected relation once.
            all_city_ids = self.db.cities_at(cells)
            all_city_ids.update(city_ids)

            for (q, r), city_id in city_ids.items():
                for dq, dr in DIRECTIONS:
                    neighbor_pos = (q + dq, r + dr)
                    neighbor_id = all_city_ids.get(neighbor_pos)

                    if neighbor_id is not None and neighbor_id != city_id:
                        # add_relation sorts IDs and INSERT OR IGNORE prevents
                        # duplicate undirected edges.
                        self.db.add_relation(city_id, neighbor_id)

            self.db.conn.commit()
            return {
                "territory_id": territory_id,
                "player_id": player_id,
                "center": center,
                "city_ids": city_ids
            }

        except Exception:
            self.db.conn.rollback()
            raise

    def add_new_territory(self):
        territories = self.db.get_territories()

        if not territories:
            return self.create_first_territory()

        occupied = self.db.occupied_coordinates()

        candidates = [
            center for center in self.candidate_centers()
            if self.valid_center(center, occupied)
        ]

        if not candidates:
            return None

        # Randomly choose among valid positions in the six growth directions.
        random.shuffle(candidates)

        player_id = self.db.next_player_id()

        for center in candidates:
            result = self.create_territory(center, player_id)
            if result is not None:
                return result

        return None


# =========================================================
# Map rendering
# =========================================================

class MapRenderer:

    def __init__(self, db):
        self.db = db
        self.pixel_positions = {}

    def render(self, filename=MAP_PATH):
        image = Image.new(
            "RGB",
            (MAP_WIDTH, MAP_HEIGHT),
            (238, 238, 238)
        )
        draw = ImageDraw.Draw(image)

        cities = self.db.get_cities()
        relations = self.db.get_relations()

        if not cities:
            self.pixel_positions = {}
            image.save(filename)
            return str(filename)

        # Find pixel bounds and center the axial world in the image.
        pixel_positions = {}
        for city in cities:
            px, py = axial_to_pixel(
                city["x"], city["y"], HEX_PIXEL_RADIUS
            )
            pixel_positions[city["id"]] = (px, py)

        min_x = min(p[0] for p in pixel_positions.values())
        max_x = max(p[0] for p in pixel_positions.values())
        min_y = min(p[1] for p in pixel_positions.values())
        max_y = max(p[1] for p in pixel_positions.values())

        world_center_x = (min_x + max_x) / 2
        world_center_y = (min_y + max_y) / 2

        offset_x = MAP_WIDTH / 2 - world_center_x
        offset_y = MAP_HEIGHT / 2 - world_center_y

        pixel_positions = {
            city_id: (x + offset_x, y + offset_y)
            for city_id, (x, y) in pixel_positions.items()
        }
        self.pixel_positions = pixel_positions

        city_by_id = {city["id"]: city for city in cities}

        # Draw neighbor connections first.
        for relation in relations:
            a = pixel_positions.get(relation["city1"])
            b = pixel_positions.get(relation["city2"])

            if a is None or b is None:
                continue

            draw.line(
                (round(a[0]), round(a[1]), round(b[0]), round(b[1])),
                fill=(95, 95, 95),
                width=LINE_WIDTH
            )

        # Draw city markers.
        for city in cities:
            x, y = pixel_positions[city["id"]]

            color_rgb = PLAYER_COLORS[
                (city["player_id"] - 1) % len(PLAYER_COLORS)
            ]

            draw.ellipse(
                (
                    round(x - CITY_PIXEL_RADIUS),
                    round(y - CITY_PIXEL_RADIUS),
                    round(x + CITY_PIXEL_RADIUS),
                    round(y + CITY_PIXEL_RADIUS)
                ),
                fill=color_rgb,
                outline=(25, 25, 25),
                width=1
            )

        image.save(filename)
        return str(filename)


# =========================================================
# Ursina application
# =========================================================

db = MapDatabase(DB_PATH)
generator = TerritoryGenerator(db)
renderer = MapRenderer(db)

renderer.render()

app = Ursina()
window.title = "Hex Territory Map"
window.color = color.rgb(238, 238, 238)

BASE_SCALE = 0.78
MIN_ZOOM = 0.12
MAX_ZOOM = 3.0
ZOOM_FACTOR = 1.12

map_texture = Texture(Image.open(MAP_PATH))

map_entity = Entity(
    parent=camera.ui,
    model="quad",
    texture=map_texture,
    scale=(BASE_SCALE, BASE_SCALE),
    position=(-0.22, 0, 0),
    collider="box"
)

zoom_level = 1.0
panning = False
last_mouse = Vec2(0, 0)

status = Text(
    parent=camera.ui,
    text="Wheel: Zoom | Middle mouse drag: Move map | Click a city",
    position=(0.22, 0.43),
    scale=1.15,
    color=color.rgb(35, 35, 35)
)

# City information panel. Hidden until a city is clicked.
city_info_panel = Entity(
    parent=camera.ui,
    model="quad",
    color=color.rgba(0, 0, 0, 245),
    scale=(0.42, 0.42),
    position=(0.55, 0.02),
    enabled=False
)

city_info_title = Text(
    parent=city_info_panel,
    text="City information",
    position=(-0.45, 0.39, -0.01),
    scale=1.55,
    color=color.rgb(25, 35, 45)
)

city_info_text = Text(
    parent=city_info_panel,
    text="",
    position=(-0.45, 0.22, -0.01),
    scale=1.25,
    color=color.rgb(25, 35, 45)
)

close_info_button = Button(
    parent=city_info_panel,
    text="X",
    position=(0.42, 0.38, -0.02),
    scale=(0.12, 0.16),
    color=color.rgb(225, 85, 65),
    on_click=lambda: setattr(city_info_panel, "enabled", False)
)
close_info_button.text_entity.color = color.rgb(35, 35, 35)
close_info_button.text_entity.scale = 1.2


def show_city_information(city_id):
    city, neighbors = db.get_city_details(city_id)

    if city is None:
        return

    city_info_title.text = f"City #{city['id']}"
    neighbor_lines = [
        f"#{n['id']}  ({n['x']}, {n['y']})"
        for n in neighbors
    ]

    neighbor_text = "\\n".join(neighbor_lines) if neighbor_lines else "None"

    city_info_text.text = (
        f"Player: {city['player_id']}\\n"
        f"Territory: {city['territory_id']}\\n"
        f"Axial coordinates: ({city['x']}, {city['y']})\\n"
        f"Neighbor count: {city['neighbor_count']}\\n"
        f"Neighbor cities:\\n{neighbor_text}"
    )

    city_info_panel.enabled = True


def city_at_world_point(world_point):
    """
    Convert the clicked map quad world point into map-image pixels,
    then find the closest rendered city marker.
    """
    local_point = map_entity.getRelativePoint(render, world_point)

    # Quad local coordinates span approximately -0.5..+0.5.
    image_x = (local_point.x + 0.5) * MAP_WIDTH
    image_y = (0.5 - local_point.y) * MAP_HEIGHT

    best_city_id = None
    best_distance_sq = None

    # Hit tolerance is in source-image pixels, independent of zoom.
    hit_radius = CITY_PIXEL_RADIUS + 5

    for city_id, (city_x, city_y) in renderer.pixel_positions.items():
        dx = image_x - city_x
        dy = image_y - city_y
        distance_sq = dx * dx + dy * dy

        if distance_sq <= hit_radius * hit_radius:
            if best_distance_sq is None or distance_sq < best_distance_sq:
                best_city_id = city_id
                best_distance_sq = distance_sq

    return best_city_id


def refresh_map():
    renderer.render()
    map_entity.texture = Texture(Image.open(MAP_PATH))


def add_territory_button():
    try:
        result = generator.add_new_territory()

        if result is None:
            status.text = "No valid position found in the six directions."
            return

        refresh_map()

        status.text = (
            f"Player {result['player_id']} | "
            f"Territory {result['territory_id']} | "
            f"Cities: {len(result['city_ids'])}"
        )

        print(
            "Created territory:",
            result["territory_id"],
            "Player:",
            result["player_id"],
            "Center:",
            result["center"],
            "Cities:",
            len(result["city_ids"])
        )

    except Exception as exc:
        status.text = f"Error: {exc}"
        raise


def reset_view():
    global zoom_level

    zoom_level = 1.0
    map_entity.scale = (BASE_SCALE, BASE_SCALE)
    map_entity.position = (-0.22, 0, 0)


add_button = Button(
    parent=camera.ui,
    text="Add Territory",
    position=(0.22, 0.30),
    scale=(0.25, 0.09),
    color=color.rgb(100, 175, 205),
    on_click=add_territory_button
)
add_button.text_entity.color = color.rgb(25, 35, 45)
add_button.text_entity.scale = 1.25

reset_button = Button(
    parent=camera.ui,
    text="Reset View",
    position=(0.22, 0.20),
    scale=(0.25, 0.085),
    color=color.rgb(185, 190, 195),
    on_click=reset_view
)
reset_button.text_entity.color = color.rgb(25, 35, 45)
reset_button.text_entity.scale = 1.25


def input(key):
    global zoom_level, panning, last_mouse

    if key == "scroll up":
        zoom_level = min(MAX_ZOOM, zoom_level * ZOOM_FACTOR)
        map_entity.scale = (
            BASE_SCALE * zoom_level,
            BASE_SCALE * zoom_level
        )

    elif key == "scroll down":
        zoom_level = max(MIN_ZOOM, zoom_level / ZOOM_FACTOR)
        map_entity.scale = (
            BASE_SCALE * zoom_level,
            BASE_SCALE * zoom_level
        )

    elif key == "middle mouse down":
        panning = True
        last_mouse = Vec2(mouse.position.x, mouse.position.y)

    elif key == "middle mouse up":
        panning = False

    elif key == "left mouse down":
        # Only select when the map itself was clicked.
        # Clicks on Add Territory / Reset View / info panel are ignored.
        if mouse.hovered_entity == map_entity and mouse.world_point is not None:
            selected_city_id = city_at_world_point(mouse.world_point)

            if selected_city_id is not None:
                show_city_information(selected_city_id)


def update():
    global last_mouse

    if panning:
        current = Vec2(mouse.position.x, mouse.position.y)
        delta = current - last_mouse

        map_entity.x += delta.x
        map_entity.y += delta.y

        last_mouse = current


def on_application_exit():
    db.close()


app.run()
