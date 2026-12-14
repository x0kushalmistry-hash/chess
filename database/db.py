"""SQLite persistence: games, key/value settings and user presets."""
from __future__ import annotations
import sqlite3
import threading

SCHEMA = """
CREATE TABLE IF NOT EXISTS games(
  id INTEGER PRIMARY KEY AUTOINCREMENT, uuid TEXT UNIQUE NOT NULL,
  white TEXT, black TEXT, mode TEXT, ai_level TEXT, human_color TEXT,
  start_ts REAL, end_ts REAL, result TEXT, termination TEXT, time_control TEXT,
  move_count INTEGER, pgn TEXT, final_fen TEXT, duration REAL, analysis TEXT);
CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS presets(
  id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, name TEXT NOT NULL, data TEXT NOT NULL,
  UNIQUE(kind, name));
"""
GAME_COLS = ("uuid", "white", "black", "mode", "ai_level", "human_color", "start_ts", "end_ts", "result",
             "termination", "time_control", "move_count", "pgn", "final_fen", "duration")


class Database:
    def __init__(self, path) -> None:
        self.conn = sqlite3.connect(str(path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        with self.lock:
            self.conn.executescript(SCHEMA)
            self.conn.commit()

    def _exec(self, sql: str, args: tuple = ()):
        with self.lock:
            cur = self.conn.execute(sql, args)
            self.conn.commit()
            return cur

    def _rows(self, sql: str, args: tuple = ()) -> list[dict]:
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def close(self) -> None:
        with self.lock:
            self.conn.close()

    # key/value
    def get_kv(self, key: str, default: str | None = None) -> str | None:
        r = self._rows("SELECT value FROM kv WHERE key=?", (key,))
        return r[0]["value"] if r else default

    def set_kv(self, key: str, value: str) -> None:
        self._exec("INSERT INTO kv(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                   (key, value))

    # games
    def save_game(self, rec: dict) -> int:
        """Insert a game once (unique uuid). Returns the row id (existing id if duplicate)."""
        cols = ",".join(GAME_COLS)
        qs = ",".join("?" for _ in GAME_COLS)
        self._exec(f"INSERT OR IGNORE INTO games({cols}) VALUES({qs})", tuple(rec.get(c) for c in GAME_COLS))
        return self._rows("SELECT id FROM games WHERE uuid=?", (rec["uuid"],))[0]["id"]

    def list_games(self, limit: int = 500) -> list[dict]:
        return self._rows("SELECT * FROM games ORDER BY COALESCE(end_ts,start_ts) DESC, id DESC LIMIT ?", (limit,))

    def get_game(self, gid: int) -> dict | None:
        r = self._rows("SELECT * FROM games WHERE id=?", (gid,))
        return r[0] if r else None

    def delete_game(self, gid: int) -> None:
        self._exec("DELETE FROM games WHERE id=?", (gid,))

    def set_analysis(self, gid: int, analysis_json: str) -> None:
        self._exec("UPDATE games SET analysis=? WHERE id=?", (analysis_json, gid))

    # presets
    def list_presets(self, kind: str) -> list[dict]:
        return self._rows("SELECT name,data FROM presets WHERE kind=? ORDER BY name COLLATE NOCASE", (kind,))

    def get_preset(self, kind: str, name: str) -> dict | None:
        r = self._rows("SELECT name,data FROM presets WHERE kind=? AND name=?", (kind, name))
        return r[0] if r else None

    def save_preset(self, kind: str, name: str, data: str, overwrite: bool = False) -> None:
        if self.get_preset(kind, name) and not overwrite:
            raise ValueError(f"A preset named '{name}' already exists")
        self._exec("INSERT INTO presets(kind,name,data) VALUES(?,?,?) "
                   "ON CONFLICT(kind,name) DO UPDATE SET data=excluded.data", (kind, name, data))

    def rename_preset(self, kind: str, old: str, new: str) -> None:
        if self.get_preset(kind, new):
            raise ValueError(f"A preset named '{new}' already exists")
        self._exec("UPDATE presets SET name=? WHERE kind=? AND name=?", (new, kind, old))

    def delete_preset(self, kind: str, name: str) -> None:
        self._exec("DELETE FROM presets WHERE kind=? AND name=?", (kind, name))
