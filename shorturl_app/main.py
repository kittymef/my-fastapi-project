import os
import secrets
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl


def db_path():
    return Path(os.getenv("SHORTURL_DATA_DIR", Path(__file__).parent / "data")) / "shorturl.db"


@contextmanager
def database():
    connection = sqlite3.connect(db_path())
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_path().parent.mkdir(parents=True, exist_ok=True)
    with database() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS links (
                short_id TEXT PRIMARY KEY NOT NULL,
                full_url TEXT NOT NULL
            )
        """)
    yield


app = FastAPI(title="Short URL Service", lifespan=lifespan)


class URLInput(BaseModel):
    url: HttpUrl


class URLInfo(BaseModel):
    short_id: str
    full_url: str
    short_url: str


def find_url(short_id):
    with database() as db:
        row = db.execute(
            "SELECT full_url FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Link not found")
    return row["full_url"]


def link_info(request, short_id, full_url):
    return URLInfo(
        short_id=short_id,
        full_url=full_url,
        short_url=str(request.url_for("redirect_to_url", short_id=short_id)),
    )


@app.post("/shorten", response_model=URLInfo, status_code=status.HTTP_201_CREATED)
def shorten(item: URLInput, request: Request):
    full_url = str(item.url)
    with database() as db:
        # Повторяем генерацию при совпадении идентификаторов.
        for _ in range(10):
            short_id = secrets.token_urlsafe(6)
            cursor = db.execute(
                "INSERT OR IGNORE INTO links (short_id, full_url) VALUES (?, ?)",
                (short_id, full_url),
            )
            if cursor.rowcount == 1:
                return link_info(request, short_id, full_url)
    raise HTTPException(status_code=503, detail="Could not generate a unique ID")


@app.get("/stats/{short_id}", response_model=URLInfo)
def get_stats(short_id: str, request: Request):
    return link_info(request, short_id, find_url(short_id))


@app.get("/{short_id}", status_code=status.HTTP_307_TEMPORARY_REDIRECT,
         response_class=RedirectResponse)
def redirect_to_url(short_id: str):
    return RedirectResponse(find_url(short_id), status_code=307)
