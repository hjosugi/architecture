from fastapi import APIRouter, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from database import Database

SCHEMA = "CREATE TABLE IF NOT EXISTS catalog_notes (slug TEXT PRIMARY KEY, note TEXT NOT NULL);"


class EditNote(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    note: str = Field(max_length=240)


def router(db: Database) -> APIRouter:
    routes = APIRouter(prefix="/catalog/notes")

    @routes.put("/{slug}")
    def edit(slug: str, body: EditNote):
        with db.connection(write=True) as conn:
            conn.execute("INSERT INTO catalog_notes VALUES (?, ?) ON CONFLICT(slug) DO UPDATE SET note=excluded.note",
                         (slug, body.note))
        return {"slug": slug, "note": body.note}

    @routes.get("")
    def search(q: str = "", after: str = ""):
        with db.connection() as conn:
            rows = conn.execute("SELECT slug, note FROM catalog_notes WHERE slug > ? AND instr(note, ?) > 0 "
                                "ORDER BY slug LIMIT 20", (after, q))
            return [dict(row) for row in rows]

    @routes.get("/{slug}")
    def read(slug: str):
        with db.connection() as conn:
            row = conn.execute("SELECT note FROM catalog_notes WHERE slug=?", (slug,)).fetchone()
        if row is None:
            return JSONResponse({"code": "unknown_note"}, status_code=404)
        return {"slug": slug, "note": row["note"]}

    @routes.delete("/{slug}", status_code=204)
    def delete(slug: str):
        with db.connection(write=True) as conn:
            conn.execute("DELETE FROM catalog_notes WHERE slug=?", (slug,))
        return Response(status_code=204)

    return routes
