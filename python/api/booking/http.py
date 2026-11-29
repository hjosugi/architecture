from collections.abc import Callable

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from database import Database

from .model import Receipt, Reserve
from .storage import get_slot


class ReservationInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    requestId: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    seats: int = Field(ge=-(2**31), le=2**31 - 1)


def router(db: Database, reserve: Callable[[Reserve], Receipt]) -> APIRouter:
    routes = APIRouter()

    @routes.get("/slots/{slot}")
    def availability(slot: str):
        with db.connection() as conn:
            row = get_slot(conn, slot)
            return {"slot": slot, "remaining": row["remaining"], "groupLimit": row["group_limit"]}

    @routes.post("/slots/{slot}/reservations", response_model=Receipt)
    def book(slot: str, body: ReservationInput):
        return reserve(Reserve(slot, body.requestId, body.seats))

    return routes
