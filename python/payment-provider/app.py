"""A separate local payment simulator. Its ledger is the idempotency boundary."""
import os
import re
import sqlite3
from contextlib import asynccontextmanager, closing

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

DB = os.getenv("PAYMENT_DB", "payments.db")


@asynccontextmanager
async def lifespan(_app):
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS charges (id TEXT PRIMARY KEY, yen INTEGER, status TEXT)")
    yield


app = FastAPI(title="Local payment simulator", lifespan=lifespan)


class Charge(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    totalYen: int = Field(ge=1, le=5000000)


@app.put("/charges/{order_id}")
def charge(order_id: str, body: Charge):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", order_id):
        return JSONResponse({"code": "invalid_key"}, status_code=400)
    with closing(sqlite3.connect(DB, timeout=10)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT yen, status FROM charges WHERE id=?", (order_id,)).fetchone()
        if row is not None:
            if row[0] != body.totalYen:
                return JSONResponse({"code": "key_conflict"}, status_code=409)
            status = row[1]
        else:
            status = "APPROVED" if body.totalYen <= 100000 else "DECLINED"
            db.execute("INSERT INTO charges VALUES (?, ?, ?)", (order_id, body.totalYen, status))
    if row is None and os.getenv("SIMULATE_LOST_REPLY") == "1":
        return JSONResponse({"code": "reply_lost_after_commit"}, status_code=503)
    return {"orderId": order_id, "totalYen": body.totalYen, "status": status}
