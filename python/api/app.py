import os
from contextlib import asynccontextmanager
from functools import partial

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from booking import rules, storage, transaction_script
from booking.http import router
from booking.model import Rejected
from booking.public import BookingFeed
from booking.reserve import handler
from catalog import notes
from database import Database
from reporting import projection
from tickets import cancel


def create_app(path: str | None = None, style: str | None = None) -> FastAPI:
    db = Database(path or os.getenv("BOOKING_DB", "booking.db"))
    style = style or os.getenv("BOOKING_STYLE", "lite")
    store = storage.SqliteBookings(db)
    strategies = {
        "script": partial(transaction_script.reserve, db),
        "lite": partial(store.reserve_once, decision=rules.lite),
        "aggregate": handler(store, rules.aggregate),
        "functional": handler(store, rules.functional),
    }
    if style not in strategies:
        raise ValueError(f"Unknown BOOKING_STYLE: {style}")
    reports = projection.Reports(db, BookingFeed(db))

    @asynccontextmanager
    async def lifespan(_app):
        with db.connection() as conn:
            conn.executescript(storage.SCHEMA + projection.SCHEMA + notes.SCHEMA + cancel.SCHEMA)
        with db.connection(write=True) as conn:
            cancel.seed(conn)
        yield

    api = FastAPI(title="Workshop booking", lifespan=lifespan)
    api.include_router(router(db, strategies[style]))
    api.include_router(notes.router(db))
    api.include_router(cancel.router(db))

    @api.exception_handler(Rejected)
    async def rejected(_request, error):
        status = {"unknown_slot": 404, "invalid_group": 422, "sold_out": 409, "key_conflict": 409}
        return JSONResponse({"code": error.code}, status_code=status[error.code])

    @api.exception_handler(RequestValidationError)
    async def invalid_request(_request, _error):
        return JSONResponse({"code": "invalid_request"}, status_code=400)

    @api.post("/reports/refresh")
    def refresh():
        return {"examined": reports.refresh()}

    @api.get("/reports/{slot}")
    def report(slot: str):
        return {"slot": slot, "booked": reports.total(slot)}

    return api


app = create_app()
