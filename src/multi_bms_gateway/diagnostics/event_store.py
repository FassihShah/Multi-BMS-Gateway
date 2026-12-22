"""Bounded SQLite event history. Events are evidence and never feed control."""

import json
import logging
import re
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from queue import Empty, Full, Queue
from threading import Event as StopSignal
from typing import Literal

from pydantic import BaseModel, ConfigDict

SCHEMA_VERSION = 1
REDACTED = "[redacted]"
# Only short identifiers and reason codes may be stored; free text is not.
_SAFE = re.compile(r"[A-Za-z0-9_.:,+-]{0,400}")
_DETAIL_KEYS = frozenset(
    {"from", "to", "reason", "charge_reasons", "discharge_reasons", "outcome", "rows"}
)
_COLUMNS = "event_id, at, run_id, revision, device_id, mode, severity, reason, details"


def redact(value: str) -> str:
    return value if _SAFE.fullmatch(value) else REDACTED


class Event(BaseModel):
    model_config = ConfigDict(frozen=True)

    event_id: str
    at: datetime
    run_id: str
    revision: int
    device_id: str | None
    mode: str
    severity: Literal["info", "warning", "error"]
    reason: str
    details: dict[str, str] = {}


class StorageUnavailable(Exception):
    pass


class EventStore:
    def __init__(
        self,
        path: Path,
        max_rows: int,
        max_age_s: float,
        utc: Callable[[], datetime],
    ) -> None:
        self._path = path
        self._max_rows = max_rows
        self._max_age = timedelta(seconds=max_age_s)
        self._utc = utc
        self._ready = False

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        try:
            if not self._ready:
                self._path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(self._path, timeout=1.0)
            try:
                with connection:  # one transaction
                    if not self._ready:
                        self._migrate(connection)
                        self._ready = True
                    yield connection
            finally:
                connection.close()
        except (sqlite3.Error, OSError) as error:
            raise StorageUnavailable(type(error).__name__) from error

    def _migrate(self, connection: sqlite3.Connection) -> None:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, SCHEMA_VERSION):
            raise sqlite3.DatabaseError("unsupported schema version")
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS events ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE,"
            "at TEXT NOT NULL, run_id TEXT NOT NULL, revision INTEGER NOT NULL,"
            "device_id TEXT, mode TEXT NOT NULL, severity TEXT NOT NULL,"
            "reason TEXT NOT NULL, details TEXT NOT NULL)"
        )
        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def add(self, events: list[Event]) -> None:
        """Insert once per event_id, then apply both retention limits."""
        rows = [
            (
                e.event_id,
                _stamp(e.at),
                redact(e.run_id),
                e.revision,
                None if e.device_id is None else redact(e.device_id),
                redact(e.mode),
                e.severity,
                redact(e.reason),
                json.dumps(
                    {k: redact(v) for k, v in e.details.items() if k in _DETAIL_KEYS}
                ),
            )
            for e in events
        ]
        with self._connect() as db:
            db.executemany(
                f"INSERT OR IGNORE INTO events ({_COLUMNS}) VALUES (?,?,?,?,?,?,?,?,?)",
                rows,
            )
            db.execute(
                "DELETE FROM events WHERE at < ?",
                (_stamp(self._utc() - self._max_age),),
            )
            db.execute(
                "DELETE FROM events WHERE id <= "
                "(SELECT id FROM events ORDER BY id DESC LIMIT 1 OFFSET ?)",
                (self._max_rows,),
            )

    def page(
        self, before: int | None, limit: int
    ) -> tuple[list[Event], int | None, bool]:
        """Newest first. Returns events, the next position and `expired`."""
        with self._connect() as db:
            if before is not None:
                oldest = db.execute("SELECT MIN(id) FROM events").fetchone()[0]
                if oldest is None or before < oldest:
                    return [], None, True
            rows = db.execute(
                f"SELECT id, {_COLUMNS} FROM events WHERE ? IS NULL OR id < ? "
                "ORDER BY id DESC LIMIT ?",
                (before, before, limit + 1),
            ).fetchall()
        more = len(rows) > limit
        rows = rows[:limit]
        return [_event(r[1:]) for r in rows], rows[-1][0] if more else None, False

    def between(self, start: datetime, end: datetime, limit: int) -> list[Event]:
        with self._connect() as db:
            rows = db.execute(
                f"SELECT {_COLUMNS} FROM events WHERE at >= ? AND at <= ? "
                "ORDER BY id LIMIT ?",
                (_stamp(start), _stamp(end), limit),
            ).fetchall()
        return [_event(r) for r in rows]


class EventWriter:
    """Bounded queue between the producers and the disk. `put` never blocks."""

    def __init__(self, store: EventStore, capacity: int = 1000) -> None:
        self._store = store
        self._queue: Queue[Event] = Queue(maxsize=capacity)
        self.dropped = 0
        self.write_errors = 0
        self.degraded = False

    def put(self, event: Event) -> None:
        try:
            self._queue.put_nowait(event)
        except Full:
            self.dropped += 1

    def write_pending(self) -> None:
        batch: list[Event] = []
        while len(batch) < 100:
            try:
                batch.append(self._queue.get_nowait())
            except Empty:
                break
        if not batch:
            return
        try:
            self._store.add(batch)
            self.degraded = False
        except StorageUnavailable as error:
            # The batch is lost; counters stay as the evidence of the gap.
            self.write_errors += 1
            self.dropped += len(batch)
            self.degraded = True
            logging.getLogger(__name__).warning("event write failed: %s", error)

    def run(self, stop: StopSignal) -> None:
        while not stop.wait(0.2):
            self.write_pending()
        while not self._queue.empty():
            self.write_pending()


def _stamp(value: datetime) -> str:
    # Fixed width UTC text, so string order is time order.
    return value.astimezone(UTC).isoformat(timespec="microseconds")


def _event(row: tuple[object, ...]) -> Event:
    names = [name.strip() for name in _COLUMNS.split(",")]
    values = dict(zip(names, row, strict=True))
    values["details"] = json.loads(str(values["details"]))
    return Event.model_validate(values)
