"""SQLite storage: tasks, the event log the bot learns from, rules, missions.

All timestamps are stored as UTC ISO strings. Due dates and times are the
Mayor's local wall-clock values ("2026-11-03", "12:30").
"""

from __future__ import annotations

import json
import os
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    building TEXT NOT NULL,
    board TEXT NOT NULL DEFAULT 'today',        -- today | waiting | construction
    status TEXT NOT NULL DEFAULT 'open',        -- open | done | dropped
    priority TEXT NOT NULL DEFAULT 'normal',    -- normal | high
    kind TEXT,                                  -- short category used for learning
    due_date TEXT,
    due_time TEXT,
    next_nudge_at TEXT,
    nudge_count INTEGER NOT NULL DEFAULT 0,
    postpone_count INTEGER NOT NULL DEFAULT 0,
    estimate_min INTEGER,
    actual_min INTEGER,
    delegated INTEGER NOT NULL DEFAULT 0,
    mission_id INTEGER,
    step_order INTEGER,
    notes TEXT,                                 -- e.g. the script for a content task
    link_id INTEGER,                            -- filming task -> its publish task
    created_at TEXT NOT NULL,
    done_at TEXT
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    task_id INTEGER,
    type TEXT NOT NULL,
    at TEXT NOT NULL,
    meta TEXT
);
CREATE TABLE IF NOT EXISTS rules (
    id INTEGER PRIMARY KEY,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS missions (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    started_at TEXT NOT NULL,
    ends_at TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS paths (
    id INTEGER PRIMARY KEY,
    building TEXT NOT NULL,
    goal TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    done_at TEXT
);
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    day TEXT NOT NULL,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS loops (
    id INTEGER PRIMARY KEY,
    who TEXT NOT NULL,
    step TEXT,                                  -- the next step
    amount INTEGER,                             -- tomans, optional
    paid INTEGER,                               -- tomans already received, optional
    followup TEXT,                              -- local date to follow up
    building TEXT NOT NULL DEFAULT 'retail',
    status TEXT NOT NULL DEFAULT 'open',        -- open | closed
    reminded_on TEXT,                           -- local date the bot last reminded
    touched_on TEXT,                            -- local date it was last followed up
    created_at TEXT NOT NULL,
    closed_at TEXT
);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY,
    building TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL DEFAULT '',              -- the part that can go to a client as it is
    private TEXT NOT NULL DEFAULT '',           -- the Mayor's own notes, never copied out
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS state (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime | None) -> str | None:
    return dt.astimezone(timezone.utc).isoformat() if dt else None


def parse_iso(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


@dataclass
class Loop:
    """An open loop: money owed, or a thing left half done with someone else."""
    id: int
    who: str
    step: str | None
    amount: int | None
    paid: int | None
    followup: str | None
    building: str
    status: str
    reminded_on: str | None
    touched_on: str | None
    created_at: str
    closed_at: str | None

    @property
    def left(self) -> int | None:
        """What is still owed, when the amount is known."""
        return self.amount - (self.paid or 0) if self.amount else None


@dataclass
class Task:
    id: int
    title: str
    building: str
    board: str
    status: str
    priority: str
    kind: str | None
    due_date: str | None
    due_time: str | None
    next_nudge_at: str | None
    nudge_count: int
    postpone_count: int
    estimate_min: int | None
    actual_min: int | None
    delegated: int
    mission_id: int | None
    step_order: int | None
    notes: str | None
    link_id: int | None
    created_at: str
    done_at: str | None
    brand: str | None = None  # the business a content or marketing task is for (a building key)
    path_id: int | None = None  # a step of a project's path; its later steps wait as status 'queued'


class DB:
    def __init__(self, path: str):
        if path != ":memory:":
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        columns = {r["name"] for r in self.conn.execute("PRAGMA table_info(tasks)")}
        for column, kind in (("notes", "TEXT"), ("link_id", "INTEGER"), ("brand", "TEXT"),
                             ("path_id", "INTEGER")):
            if column not in columns:  # databases created by an older version
                self.conn.execute(f"ALTER TABLE tasks ADD COLUMN {column} {kind}")
        self.conn.commit()

    # --- state -----------------------------------------------------------
    def get_state(self, key: str) -> str | None:
        row = self.conn.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return row["value"] if row else None

    def set_state(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO state(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
        self.conn.commit()

    # --- tasks -----------------------------------------------------------
    def add_task(
        self,
        title: str,
        building: str,
        board: str = "today",
        *,
        priority: str = "normal",
        kind: str | None = None,
        due_date: str | None = None,
        due_time: str | None = None,
        next_nudge_at: datetime | None = None,
        estimate_min: int | None = None,
        delegated: bool = False,
        mission_id: int | None = None,
        step_order: int | None = None,
        notes: str | None = None,
        link_id: int | None = None,
        brand: str | None = None,
        path_id: int | None = None,
        status: str = "open",
        now: datetime | None = None,
    ) -> Task:
        now = now or utcnow()
        cur = self.conn.execute(
            "INSERT INTO tasks(title, building, board, priority, kind, due_date, due_time, "
            "next_nudge_at, estimate_min, delegated, mission_id, step_order, notes, link_id, brand, path_id, "
            "status, created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                title, building, board, priority, kind, due_date, due_time,
                iso(next_nudge_at), estimate_min, int(delegated), mission_id,
                step_order, notes, link_id, brand, path_id, status, iso(now),
            ),
        )
        self.conn.commit()
        self.log(cur.lastrowid, "created", now=now)
        return self.get_task(cur.lastrowid)

    def get_task(self, task_id: int) -> Task | None:
        row = self.conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        return Task(**dict(row)) if row else None

    def update_task(self, task_id: int, **fields) -> None:
        if not fields:
            return
        for k, v in fields.items():
            if isinstance(v, datetime):
                fields[k] = iso(v)
        cols = ", ".join(f"{k}=?" for k in fields)
        self.conn.execute(f"UPDATE tasks SET {cols} WHERE id=?", (*fields.values(), task_id))
        self.conn.commit()

    def open_tasks(self) -> list[Task]:
        rows = self.conn.execute(
            "SELECT * FROM tasks WHERE status='open' ORDER BY "
            "CASE priority WHEN 'high' THEN 0 ELSE 1 END, due_date IS NULL, due_date, due_time, id"
        ).fetchall()
        return [Task(**dict(r)) for r in rows]

    def tasks_due_for_nudge(self, now: datetime) -> list[Task]:
        rows = self.conn.execute(
            "SELECT * FROM tasks WHERE status='open' AND next_nudge_at IS NOT NULL "
            "AND next_nudge_at <= ? ORDER BY next_nudge_at",
            (iso(now),),
        ).fetchall()
        return [Task(**dict(r)) for r in rows]

    def done_between(self, start: datetime, end: datetime) -> list[Task]:
        rows = self.conn.execute(
            "SELECT * FROM tasks WHERE status='done' AND done_at >= ? AND done_at < ? ORDER BY done_at",
            (iso(start), iso(end)),
        ).fetchall()
        return [Task(**dict(r)) for r in rows]

    def done_tasks(self) -> list[Task]:
        rows = self.conn.execute("SELECT * FROM tasks WHERE status='done'").fetchall()
        return [Task(**dict(r)) for r in rows]

    def history(self, limit: int = 40) -> list[tuple[Task, str]]:
        """Tasks most recently finished or removed, each with when that happened, newest first."""
        rows = self.conn.execute(
            "SELECT t.*, MAX(e.at) AS happened FROM events e JOIN tasks t ON t.id = e.task_id "
            "WHERE e.type IN ('done', 'dropped') AND t.status IN ('done', 'dropped') "
            "GROUP BY t.id ORDER BY happened DESC LIMIT ?",
            (limit,),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            happened = d.pop("happened")
            out.append((Task(**d), happened))
        return out

    def floors_by_building(self) -> dict[str, int]:
        rows = self.conn.execute(
            "SELECT building, COUNT(*) AS n FROM tasks WHERE status='done' GROUP BY building"
        ).fetchall()
        return {r["building"]: r["n"] for r in rows}

    # --- events ----------------------------------------------------------
    def log(self, task_id: int | None, type_: str, *, now: datetime | None = None, **meta) -> None:
        self.conn.execute(
            "INSERT INTO events(task_id, type, at, meta) VALUES(?,?,?,?)",
            (task_id, type_, iso(now or utcnow()), json.dumps(meta, ensure_ascii=False) if meta else None),
        )
        self.conn.commit()

    def events_for(self, task_id: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM events WHERE task_id=? ORDER BY at", (task_id,)
        ).fetchall()

    # --- rules -----------------------------------------------------------
    def add_rule(self, text: str) -> None:
        self.conn.execute("INSERT INTO rules(text, created_at) VALUES(?, ?)", (text, iso(utcnow())))
        self.conn.commit()

    def rules(self) -> list[str]:
        return [r["text"] for r in self.conn.execute("SELECT text FROM rules ORDER BY id")]

    # --- missions --------------------------------------------------------
    def add_mission(self, name: str, started_at: datetime, ends_at: datetime) -> int:
        cur = self.conn.execute(
            "INSERT INTO missions(name, started_at, ends_at) VALUES(?,?,?)",
            (name, iso(started_at), iso(ends_at)),
        )
        self.conn.commit()
        return cur.lastrowid

    def active_missions(self, now: datetime) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM missions WHERE active=1 AND ends_at > ?", (iso(now),)
        ).fetchall()

    def mission_steps(self, mission_id: int) -> list[Task]:
        rows = self.conn.execute(
            "SELECT * FROM tasks WHERE mission_id=? ORDER BY step_order", (mission_id,)
        ).fetchall()
        return [Task(**dict(r)) for r in rows]

    def close_mission(self, mission_id: int) -> None:
        self.conn.execute("UPDATE missions SET active=0 WHERE id=?", (mission_id,))
        self.conn.commit()

    # --- notes: each building's info shelf (price sheets, templates, leads) ---
    def add_note(self, building: str, title: str, body: str, private: str, now: datetime) -> int:
        cur = self.conn.execute(
            "INSERT INTO notes(building, title, body, private, created_at, updated_at) VALUES(?,?,?,?,?,?)",
            (building, title, body, private, iso(now), iso(now)),
        )
        self.conn.commit()
        return cur.lastrowid

    def get_note(self, note_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()

    def update_note(self, note_id: int, now: datetime, **fields) -> None:
        fields = {k: v for k, v in fields.items() if k in ("building", "title", "body", "private")}
        if not fields:
            return
        sets = ", ".join(f"{k}=?" for k in fields)
        self.conn.execute(f"UPDATE notes SET {sets}, updated_at=? WHERE id=?", (*fields.values(), iso(now), note_id))
        self.conn.commit()

    def delete_note(self, note_id: int) -> None:
        self.conn.execute("DELETE FROM notes WHERE id=?", (note_id,))
        self.conn.commit()

    def notes(self) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM notes ORDER BY building, id").fetchall()

    # --- reports: the morning and evening briefs, kept in City Hall --------
    def add_report(self, kind: str, day: str, text: str, now: datetime) -> int:
        cur = self.conn.execute(
            "INSERT INTO reports(kind, day, text, created_at) VALUES(?,?,?,?)", (kind, day, text, iso(now))
        )
        self.conn.commit()
        return cur.lastrowid

    def reports(self, limit: int = 14) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM reports ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

    # --- paths -----------------------------------------------------------
    def add_path(self, building: str, goal: str, now: datetime) -> int:
        cur = self.conn.execute(
            "INSERT INTO paths(building, goal, created_at) VALUES(?,?,?)", (building, goal, iso(now))
        )
        self.conn.commit()
        return cur.lastrowid

    def get_path(self, path_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM paths WHERE id=?", (path_id,)).fetchone()

    def active_paths(self) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM paths WHERE active=1 ORDER BY id").fetchall()

    def path_steps(self, path_id: int) -> list[Task]:
        """Every step of a path, done, open and queued, in order."""
        rows = self.conn.execute(
            "SELECT * FROM tasks WHERE path_id=? AND status != 'dropped' ORDER BY step_order, id", (path_id,)
        ).fetchall()
        return [Task(**dict(r)) for r in rows]

    def close_path(self, path_id: int, now: datetime) -> None:
        self.conn.execute("UPDATE paths SET active=0, done_at=? WHERE id=?", (iso(now), path_id))
        self.conn.commit()

    # --- open loops: receivables and things waiting on someone -----------
    LOOP_FIELDS = ("who", "step", "amount", "paid", "followup", "building", "status", "reminded_on", "touched_on",
                   "closed_at")

    def add_loop(self, who: str, now: datetime, **fields) -> Loop:
        fields = {k: v for k, v in fields.items() if k in self.LOOP_FIELDS}
        cols = ["who", "created_at", *fields]
        cur = self.conn.execute(
            f"INSERT INTO loops({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})",
            (who, iso(now), *fields.values()),
        )
        self.conn.commit()
        return self.get_loop(cur.lastrowid)

    def get_loop(self, loop_id: int) -> Loop | None:
        row = self.conn.execute("SELECT * FROM loops WHERE id=?", (loop_id,)).fetchone()
        return Loop(**dict(row)) if row else None

    def update_loop(self, loop_id: int, **fields) -> None:
        fields = {k: v for k, v in fields.items() if k in self.LOOP_FIELDS}
        if fields:
            cols = ", ".join(f"{k}=?" for k in fields)
            self.conn.execute(f"UPDATE loops SET {cols} WHERE id=?", (*fields.values(), loop_id))
            self.conn.commit()

    def open_loops(self) -> list[Loop]:
        rows = self.conn.execute(
            "SELECT * FROM loops WHERE status='open' ORDER BY followup IS NULL, followup, id"
        ).fetchall()
        return [Loop(**dict(r)) for r in rows]
