from datetime import UTC, datetime, timedelta

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from database import Database
from tickets.policy import AlreadyCancelled, Approve, Order, Reject, State, decide

SCHEMA = """
CREATE TABLE IF NOT EXISTS ticket_orders (
    id TEXT PRIMARY KEY, paid_yen INTEGER NOT NULL CHECK (paid_yen > 0),
    placed_at TEXT NOT NULL, state TEXT NOT NULL CHECK (state IN ('PAID','SHIPPED','CANCELLED'))
);
CREATE TABLE IF NOT EXISTS ticket_credits (
    order_id TEXT PRIMARY KEY REFERENCES ticket_orders(id), yen INTEGER NOT NULL CHECK (yen >= 0)
);
"""


def seed(conn):
    now = datetime.now(UTC)
    for order_id, hours, state in (("recent", 1, State.PAID), ("late", 25, State.PAID), ("shipped", 1, State.SHIPPED)):
        conn.execute("INSERT INTO ticket_orders VALUES (?, 1001, ?, ?) ON CONFLICT(id) DO NOTHING",
                     (order_id, (now - timedelta(hours=hours)).isoformat(), state))


def cancel_order(db: Database, order_id: str) -> int | Reject:
    with db.connection(write=True) as conn:
        row = conn.execute("SELECT state, paid_yen, placed_at FROM ticket_orders WHERE id=?", (order_id,)).fetchone()
        if row is None:
            return Reject("unknown_order")
        order = Order(State(row["state"]), row["paid_yen"], datetime.fromisoformat(row["placed_at"]))
        match decide(order, datetime.now(UTC)):
            case Reject() as refused:
                return refused
            case AlreadyCancelled():
                return conn.execute("SELECT yen FROM ticket_credits WHERE order_id=?", (order_id,)).fetchone()[0]
            case Approve(yen):
                conn.execute("INSERT INTO ticket_credits VALUES (?, ?)", (order_id, yen))
                conn.execute("UPDATE ticket_orders SET state='CANCELLED' WHERE id=?", (order_id,))
                return yen


def router(db: Database) -> APIRouter:
    routes = APIRouter(prefix="/ticket-orders")

    @routes.post("/{order_id}/cancel")
    def cancel(order_id: str):
        result = cancel_order(db, order_id)
        if isinstance(result, Reject):
            return JSONResponse({"code": result.code}, status_code=404 if result.code == "unknown_order" else 409)
        return {"orderId": order_id, "refundYen": result}

    return routes
