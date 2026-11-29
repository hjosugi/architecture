from booking.public import BookingFeed, SeatsReserved
from database import Database

SCHEMA = """
CREATE TABLE IF NOT EXISTS report_inbox (event_id INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS seat_totals (slot TEXT PRIMARY KEY, booked INTEGER NOT NULL);
"""


class Reports:
    def __init__(self, db: Database, feed: BookingFeed):
        self.db = db
        self.feed = feed

    def apply(self, event: SeatsReserved) -> None:
        with self.db.connection(write=True) as conn:
            first = conn.execute("INSERT OR IGNORE INTO report_inbox VALUES (?)", (event.event_id,))
            if first.rowcount:
                conn.execute(
                    "INSERT INTO seat_totals VALUES (?, ?) ON CONFLICT(slot) "
                    "DO UPDATE SET booked=booked+excluded.booked",
                    (event.slot, event.seats),
                )

    def refresh(self) -> int:
        events = self.feed.pending()
        for event in events:
            self.apply(event)
            self.feed.acknowledge(event.event_id)
        return len(events)

    def total(self, slot: str) -> int:
        with self.db.connection() as conn:
            row = conn.execute("SELECT booked FROM seat_totals WHERE slot=?", (slot,)).fetchone()
            return row["booked"] if row else 0
