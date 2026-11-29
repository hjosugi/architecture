from sqlite3 import Connection, Row

from database import Database

from .model import Receipt, Rejected, Reserve
from .reserve import Decision

SCHEMA = """
CREATE TABLE IF NOT EXISTS slots (
    slot TEXT PRIMARY KEY,
    remaining INTEGER NOT NULL CHECK(remaining >= 0),
    group_limit INTEGER NOT NULL CHECK(group_limit > 0)
);
CREATE TABLE IF NOT EXISTS bookings (
    slot TEXT NOT NULL REFERENCES slots, request_id TEXT NOT NULL,
    seats INTEGER NOT NULL, remaining_after INTEGER NOT NULL,
    PRIMARY KEY(slot, request_id)
);
CREATE TABLE IF NOT EXISTS booking_outbox (
    event_id INTEGER PRIMARY KEY, slot TEXT NOT NULL, request_id TEXT NOT NULL,
    seats INTEGER NOT NULL, delivered INTEGER NOT NULL DEFAULT 0,
    UNIQUE(slot, request_id)
);
INSERT OR IGNORE INTO slots VALUES ('general', 8, 4), ('studio', 6, 2), ('last', 1, 1);
"""


def get_slot(conn: Connection, slot: str) -> Row:
    row = conn.execute("SELECT remaining, group_limit FROM slots WHERE slot=?", (slot,)).fetchone()
    if row is None:
        raise Rejected("unknown_slot")
    return row


def previous(conn: Connection, command: Reserve) -> Receipt | None:
    row = conn.execute(
        "SELECT seats, remaining_after FROM bookings WHERE slot=? AND request_id=?",
        (command.slot, command.request_id),
    ).fetchone()
    if row is None:
        return None
    if row["seats"] != command.seats:
        raise Rejected("key_conflict")
    return Receipt(command.slot, command.request_id, row["seats"], row["remaining_after"])


def record(conn: Connection, command: Reserve, remaining: int) -> Receipt:
    args = (command.slot, command.request_id, command.seats)
    conn.execute("INSERT INTO bookings VALUES (?, ?, ?, ?)", (*args, remaining))
    conn.execute("INSERT INTO booking_outbox(slot, request_id, seats) VALUES (?, ?, ?)", args)
    return Receipt(*args, remaining)


class SqliteBookings:
    def __init__(self, db: Database):
        self.db = db

    def reserve_once(self, command: Reserve, decision: Decision) -> Receipt:
        with self.db.connection(write=True) as conn:
            slot = get_slot(conn, command.slot)
            receipt = previous(conn, command)
            if receipt is not None:
                return receipt
            remaining = decision(slot["remaining"], slot["group_limit"], command.seats)
            conn.execute("UPDATE slots SET remaining=? WHERE slot=?", (remaining, command.slot))
            return record(conn, command, remaining)
