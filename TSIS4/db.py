import psycopg2
from config import DB_CONFIG


class DatabaseManager:
    def __init__(self):
        self.conn = None
        self.connected = False
        self.connect()

    def connect(self):
        try:
            self.conn = psycopg2.connect(**DB_CONFIG)
            self.conn.autocommit = True
            self.connected = True
            self.init_tables()
        except psycopg2.Error as e:
            print(f"[DB Warning] Could not connect to PostgreSQL: {e}")
            self.connected = False

    def init_tables(self):
        if not self.connected:
            return
        with self.conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    id       SERIAL PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS game_sessions (
                    id            SERIAL PRIMARY KEY,
                    player_id     INTEGER REFERENCES players(id) ON DELETE CASCADE,
                    score         INTEGER   NOT NULL,
                    level_reached INTEGER   NOT NULL,
                    played_at     TIMESTAMP DEFAULT NOW()
                );
            """)

    def get_or_create_player(self, username):
        if not self.connected or not username.strip():
            return None
        clean_name = username.strip()[:50]
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO players (username)
                    VALUES (%s)
                    ON CONFLICT (username) DO UPDATE SET username = EXCLUDED.username
                    RETURNING id;
                    """,
                    (clean_name,),
                )
                return cur.fetchone()[0]
        except psycopg2.Error as e:
            print(f"[DB Error] get_or_create_player: {e}")
            return None

    def save_session(self, username, score, level_reached):
        if not self.connected:
            return
        player_id = self.get_or_create_player(username)
        if player_id is None:
            return
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO game_sessions (player_id, score, level_reached)
                    VALUES (%s, %s, %s);
                    """,
                    (player_id, score, level_reached),
                )
        except psycopg2.Error as e:
            print(f"[DB Error] save_session: {e}")

    def get_personal_best(self, username):
        if not self.connected or not username.strip():
            return 0
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT COALESCE(MAX(gs.score), 0)
                    FROM game_sessions gs
                    JOIN players p ON gs.player_id = p.id
                    WHERE p.username = %s;
                    """,
                    (username.strip(),),
                )
                result = cur.fetchone()
                return result[0] if result else 0
        except psycopg2.Error as e:
            print(f"[DB Error] get_personal_best: {e}")
            return 0

    def get_top_10(self):
        """Returns list of tuples: (username, score, level_reached, played_at_str)"""
        if not self.connected:
            return []
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT p.username, gs.score, gs.level_reached,
                           TO_CHAR(gs.played_at, 'YYYY-MM-DD HH24:MI')
                    FROM game_sessions gs
                    JOIN players p ON gs.player_id = p.id
                    ORDER BY gs.score DESC, gs.level_reached DESC, gs.played_at ASC
                    LIMIT 10;
                    """
                )
                return cur.fetchall()
        except psycopg2.Error as e:
            print(f"[DB Error] get_top_10: {e}")
            return []

    def close(self):
        if self.conn:
            self.conn.close()