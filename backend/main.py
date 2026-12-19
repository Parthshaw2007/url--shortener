import os
import random
import re
import string
from datetime import datetime, timedelta, timezone
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import RedirectResponse 
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from database import get_connection, init_db

load_dotenv()
ADMIN_SECRET = os.getenv("ADMIN_SECRET")

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5500", "http://127.0.0.1:5500",
    "http://localhost:3000", "http://127.0.0.1:3000",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
init_db()


class ShortenRequest(BaseModel):
    original_url: str
    custom_alias: Optional[str] = None
    expires_in_minutes: Optional[int] = None


def code_exists(conn, code):
    row = conn.execute(
        "SELECT 1 FROM links WHERE short_code = ?", (code,)
    ).fetchone()
    return row is not None


@app.post("/shorten", status_code=201)
def shorten(body: ShortenRequest, x_api_key: Optional[str] = Header(default=None)):
    if not ADMIN_SECRET or x_api_key != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")

    if not body.original_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="URL must start with http:// or https://")

    if body.expires_in_minutes is not None and body.expires_in_minutes <= 0:
        raise HTTPException(status_code=400, detail="expires_in_minutes must be greater than 0")

    conn = get_connection()
    try:
        if body.custom_alias:
            code = body.custom_alias
            if not re.fullmatch(r"[A-Za-z0-9_-]+", code):
                raise HTTPException(status_code=400, detail="Alias can have only letters, numbers, - and _")
            if code_exists(conn, code):
                raise HTTPException(status_code=409, detail="Alias already exists")
        else:
            while True:
                code = "".join(random.choices(string.ascii_letters + string.digits, k=6))
                if not code_exists(conn, code):
                    break

        now = datetime.now(timezone.utc)
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        created_at = now.strftime(fmt)
        expires_at = None
        if body.expires_in_minutes:
            expires_at = (now + timedelta(minutes=body.expires_in_minutes)).strftime(fmt)

        conn.execute(
            "INSERT INTO links (short_code, original_url, clicks, expires_at, created_at) VALUES (?, ?, 0, ?, ?)",
            (code, body.original_url, expires_at, created_at),
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "short_code": code,
        "short_url": f"http://localhost:8000/{code}",
        "original_url": body.original_url,
        "expires_at": expires_at,
    }
@app.get("/{short_code}")
def redirect(short_code: str):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT original_url, expires_at FROM links WHERE short_code = ?",
            (short_code,),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Link not found")

        if row["expires_at"]:
            expires = datetime.strptime(
                row["expires_at"], "%Y-%m-%dT%H:%M:%SZ"
            ).replace(tzinfo=timezone.utc)
            if expires < datetime.now(timezone.utc):
                raise HTTPException(status_code=410, detail="Link expired")

        conn.execute(
            "UPDATE links SET clicks = clicks + 1 WHERE short_code = ?",
            (short_code,),
        )
        conn.commit()
    finally:
        conn.close()
    return RedirectResponse(url=row["original_url"], status_code=302)

@app.get("/api/links")
def list_links():
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT short_code, original_url, clicks, created_at, expires_at "
            "FROM links ORDER BY created_at DESC"
        ).fetchall()
    finally:
        conn.close()

    now = datetime.now(timezone.utc)
    result = []
    for r in rows:
        is_expired = False
        if r["expires_at"]:
            exp = datetime.strptime(r["expires_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            is_expired = exp < now
        result.append({
            "short_code": r["short_code"],
            "original_url": r["original_url"],
            "clicks": r["clicks"],
            "created_at": r["created_at"],
            "expires_at": r["expires_at"],
            "is_expired": is_expired,
        })
    return result


@app.delete("/api/links/{short_code}")
def delete_link(short_code: str, x_api_key: Optional[str] = Header(default=None)):
    if not ADMIN_SECRET or x_api_key != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    conn = get_connection()
    try:
        if not code_exists(conn, short_code):
            raise HTTPException(status_code=404, detail="Link not found")
        conn.execute("DELETE FROM links WHERE short_code = ?", (short_code,))
        conn.commit()
    finally:
        conn.close()
    return {"message": f"{short_code} deleted"}