from database import Database

from .model import Receipt, Rejected, Reserve
from .storage import get_slot, previous, record


def reserve(db: Database, command: Reserve) -> Receipt:
    with db.connection(write=True) as conn:
        slot = get_slot(conn, command.slot)
        receipt = previous(conn, command)
        if receipt is not None:
            return receipt
        if not 1 <= command.seats <= slot["group_limit"]:
            raise Rejected("invalid_group")
        changed = conn.execute(
            "UPDATE slots SET remaining=remaining-? WHERE slot=? AND remaining>=?",
            (command.seats, command.slot, command.seats),
        )
        if changed.rowcount == 0:
            raise Rejected("sold_out")
        return record(conn, command, slot["remaining"] - command.seats)
