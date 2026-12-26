import hashlib
import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = os.getenv("OWNER_DB_PATH", "/data/owner_lock.db")
OWNER_CODE_SHA256 = os.getenv("OWNER_CODE_SHA256", "").strip().lower()

app = FastAPI(title="SafeChat Owner Lock API")


def get_conn() -> sqlite3.Connection:
    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS owner_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            claimed INTEGER NOT NULL DEFAULT 0,
            owner_phone TEXT NOT NULL DEFAULT ''
        )
        """
    )
    conn.execute(
        "INSERT OR IGNORE INTO owner_state (id, claimed, owner_phone) VALUES (1, 0, '')"
    )
    conn.commit()
    return conn


class ClaimRequest(BaseModel):
    phone: str
    code: str


@app.get("/health")
def health():
    return {
        "ok": True,
        "code_configured": bool(OWNER_CODE_SHA256),
        "db_path": DB_PATH,
    }


@app.get("/api/owner/status")
def owner_status():
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT claimed, owner_phone FROM owner_state WHERE id = 1"
        ).fetchone()
        claimed = bool(row and row[0] == 1)
        owner_phone = row[1] if row else ""
        return {"claimed": claimed, "owner_phone": owner_phone}
    finally:
        conn.close()


@app.post("/api/owner/claim")
def claim_owner(req: ClaimRequest):
    if not OWNER_CODE_SHA256:
        raise HTTPException(
            status_code=500,
            detail="OWNER_CODE_SHA256 روی سرور تنظیم نشده است.",
        )

    phone = req.phone.strip()
    if not phone:
        raise HTTPException(status_code=400, detail="شماره موبایل الزامی است.")

    candidate_hash = hashlib.sha256(req.code.strip().encode("utf-8")).hexdigest().lower()

    conn = get_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT claimed, owner_phone FROM owner_state WHERE id = 1"
        ).fetchone()
        if row and row[0] == 1:
            conn.rollback()
            raise HTTPException(
                status_code=409,
                detail=f"مالکیت قبلاً توسط {row[1]} ثبت شده و قفل است.",
            )

        if not hashlib.compare_digest(candidate_hash, OWNER_CODE_SHA256):
            conn.rollback()
            raise HTTPException(status_code=403, detail="کد مالکیت نامعتبر است.")

        conn.execute(
            "UPDATE owner_state SET claimed = 1, owner_phone = ? WHERE id = 1",
            (phone,),
        )
        conn.commit()
        return {
            "claimed": True,
            "owner_phone": phone,
            "message": "شما به‌عنوان اولین کاربر، مالک رسمی اپ شدید و قفل سراسری فعال شد.",
        }
    except HTTPException:
        raise
    except Exception as exc:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        conn.close()
