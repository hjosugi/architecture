from dataclasses import dataclass

from database import Database


@dataclass(frozen=True)
class SeatsReserved:
    event_id: int
    slot: str
    seats: int


class BookingFeed:
    def __init__(self, db: Database):
        self.db = db

    def pending(self) -> list[SeatsReserved]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT event_id, slot, seats FROM booking_outbox "
                "WHERE delivered=0 ORDER BY event_id LIMIT 100"
            )
            return [SeatsReserved(*row) for row in rows]

    def acknowledge(self, event_id: int) -> None:
        with self.db.connection(write=True) as conn:
            conn.execute("UPDATE booking_outbox SET delivered=1 WHERE event_id=?", (event_id,))
