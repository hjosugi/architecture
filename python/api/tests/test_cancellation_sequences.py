"""Compare a small reference state machine with the SQLite use case."""
import itertools
from pathlib import Path
import tempfile
import unittest

from database import Database
from tickets.cancel import SCHEMA, cancel_order, seed
from tickets.policy import Reject


class CancellationSequencesTest(unittest.TestCase):
    def test_short_histories_preserve_credit_and_receipt(self):
        operations = ("cancel", "discard_reply", "reconnect")
        for ticket in ("late", "shipped"):
            for history in itertools.product(operations, repeat=3):
                with self.subTest(ticket=ticket, history=history), tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "tickets.db"
                    db = Database(path)
                    with db.connection() as conn:
                        conn.executescript(SCHEMA)
                        seed(conn)
                    state = "PAID" if ticket == "late" else "SHIPPED"
                    for op in history:
                        if op == "reconnect":
                            db = Database(path)
                        else:
                            reply = cancel_order(db, ticket)
                            if state == "SHIPPED":
                                expected = Reject("already_shipped")
                            else:
                                state = "CANCELLED"
                                expected = 800
                            if op == "cancel":
                                self.assertEqual(reply, expected)
                        with db.connection() as conn:
                            observed = conn.execute("SELECT state FROM ticket_orders WHERE id=?", (ticket,)).fetchone()[0]
                            credits = conn.execute("SELECT yen FROM ticket_credits WHERE order_id=?", (ticket,)).fetchall()
                        self.assertEqual(observed, state)
                        self.assertEqual([row[0] for row in credits], [800] if state == "CANCELLED" else [])
