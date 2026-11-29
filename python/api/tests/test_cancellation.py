import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
import sqlite3

from database import Database
from tickets.cancel import SCHEMA, cancel_order, seed
from tickets.policy import AlreadyCancelled, Approve, Order, Reject, State, decide


class PolicyTest(unittest.TestCase):
    placed = datetime(2026, 1, 1, tzinfo=UTC)

    def test_policy_cases(self):
        day = timedelta(days=1)
        tick = timedelta(microseconds=1)
        cases = [
            (State.PAID, 1001, day - tick, Approve(1001)),
            (State.PAID, 1001, day, Approve(800)),
            (State.PAID, 1, day + tick, Approve(0)),
            (State.PAID, 1001, -tick, Reject("clock_before_order")),
            (State.SHIPPED, 1001, day, Reject("already_shipped")),
            (State.CANCELLED, 1001, day, AlreadyCancelled()),
        ]
        for state, yen, elapsed, expected in cases:
            with self.subTest(state=state, yen=yen, elapsed=elapsed):
                self.assertEqual(decide(Order(state, yen, self.placed), self.placed + elapsed), expected)

    def test_failure_after_credit_rolls_back_and_retry_reuses_recorded_amount(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Database(Path(directory) / "tickets.db")
            with db.connection() as conn:
                conn.executescript(SCHEMA)
                seed(conn)
                conn.execute("""CREATE TRIGGER stop_cancel BEFORE UPDATE ON ticket_orders
                                BEGIN SELECT RAISE(ABORT, 'stop before status change'); END""")
            with self.assertRaises(sqlite3.IntegrityError):
                cancel_order(db, "recent")
            with db.connection() as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM ticket_credits").fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT state FROM ticket_orders WHERE id='recent'").fetchone()[0], "PAID")
                conn.execute("DROP TRIGGER stop_cancel")
            self.assertEqual(cancel_order(db, "recent"), 1001)
            with db.connection(write=True) as conn:
                conn.execute("UPDATE ticket_orders SET placed_at=? WHERE id='recent'", (self.placed.isoformat(),))
            self.assertEqual(cancel_order(db, "recent"), 1001)
