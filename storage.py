import hashlib
import json
import os
import sqlite3
import time
import uuid


class SecureStore:
    OWNER_CODE_SHA256 = hashlib.sha256("ggg3124japppoj".encode("utf-8")).hexdigest()

    def __init__(self, db_path: str = "safechat.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_db()

    def _init_db(self):
        cur = self.conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                phone TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                username TEXT DEFAULT '',
                email TEXT DEFAULT '',
                email_otp_login INTEGER DEFAULT 0,
                hide_phone INTEGER DEFAULT 0,
                impossible_security_enabled INTEGER DEFAULT 0,
                four_passwords_json TEXT DEFAULT '[]',
                retry_active INTEGER DEFAULT 0,
                retry_deadline REAL DEFAULT 0,
                retry_code_hash TEXT DEFAULT '',
                permanently_locked INTEGER DEFAULT 0,
                is_owner INTEGER DEFAULT 0,
                font_name TEXT DEFAULT 'Default',
                theme_name TEXT DEFAULT 'Midnight'
            )
        """)

        cols = [row[1] for row in cur.execute("PRAGMA table_info(accounts)").fetchall()]
        if "is_owner" not in cols:
            cur.execute("ALTER TABLE accounts ADD COLUMN is_owner INTEGER DEFAULT 0")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS system_meta (
                meta_key TEXT PRIMARY KEY,
                meta_value TEXT NOT NULL
            )
        """)
        cur.execute("INSERT OR IGNORE INTO system_meta (meta_key, meta_value) VALUES ('owner_phone', '')")
        cur.execute("INSERT OR IGNORE INTO system_meta (meta_key, meta_value) VALUES ('owner_claimed', '0')")
        self.conn.commit()

    @staticmethod
    def _hash_secret(secret: str, salt: bytes | None = None) -> str:
        if salt is None:
            salt = os.urandom(16)
        dk = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, 120_000)
        return f"{salt.hex()}:{dk.hex()}"

    @classmethod
    def _verify_secret(cls, secret: str, stored: str) -> bool:
        try:
            salt_hex, dk_hex = stored.split(":", 1)
            salt = bytes.fromhex(salt_hex)
            candidate = cls._hash_secret(secret, salt).split(":", 1)[1]
            return hashlib.compare_digest(candidate, dk_hex)
        except Exception:
            return False

    def register_or_login(self, phone: str, password: str) -> tuple[bool, str]:
        cur = self.conn.cursor()
        row = cur.execute("SELECT * FROM accounts WHERE phone = ?", (phone,)).fetchone()
        now = time.time()

        if row is None:
            pw_hash = self._hash_secret(password)
            cur.execute("INSERT INTO accounts (phone, password_hash) VALUES (?, ?)", (phone, pw_hash))
            self.conn.commit()
            return True, "حساب جدید ساخته شد و وارد شدید."

        cols = [d[0] for d in cur.description]
        acc = dict(zip(cols, row))

        if acc["permanently_locked"]:
            return False, "این اکانت به‌دلیل عدم تایید پسورد ریتاری تا ۱ ساعت، برای همیشه مسدود شده است."

        if acc["retry_active"] and now > acc["retry_deadline"]:
            cur.execute(
                "UPDATE accounts SET permanently_locked = 1, retry_active = 0 WHERE phone = ?",
                (phone,),
            )
            self.conn.commit()
            return False, "مهلت ۱ ساعته پسورد ریتاری تمام شد؛ اکانت برای همیشه مسدود شد."

        if not self._verify_secret(password, acc["password_hash"]):
            return False, "رمز عبور اشتباه است."

        return True, "ورود اولیه تایید شد."

    def get_account(self, phone: str) -> dict | None:
        cur = self.conn.cursor()
        row = cur.execute("SELECT * FROM accounts WHERE phone = ?", (phone,)).fetchone()
        if not row:
            return None
        cols = [d[0] for d in cur.description]
        return dict(zip(cols, row))

    # ---------------- مالکیت یک‌بارمصرف و همگام‌سازی ----------------

    def is_ownership_claimed(self) -> bool:
        row = self.conn.execute(
            "SELECT meta_value FROM system_meta WHERE meta_key = 'owner_claimed'"
        ).fetchone()
        return bool(row and row[0] == "1")

    def get_owner_phone(self) -> str:
        row = self.conn.execute(
            "SELECT meta_value FROM system_meta WHERE meta_key = 'owner_phone'"
        ).fetchone()
        return row[0] if row else ""

    def sync_owner_state(self, claimed: bool, owner_phone: str):
        claimed_val = "1" if claimed else "0"
        clean_phone = (owner_phone or "").strip()
        with self.conn:
            self.conn.execute(
                "UPDATE system_meta SET meta_value = ? WHERE meta_key = 'owner_claimed'",
                (claimed_val,),
            )
            self.conn.execute(
                "UPDATE system_meta SET meta_value = ? WHERE meta_key = 'owner_phone'",
                (clean_phone,),
            )
            if claimed and clean_phone:
                self.conn.execute(
                    "UPDATE accounts SET is_owner = CASE WHEN phone = ? THEN 1 ELSE 0 END",
                    (clean_phone,),
                )
            elif not claimed:
                self.conn.execute("UPDATE accounts SET is_owner = 0")

    def claim_ownership(self, phone: str, code: str) -> tuple[bool, str]:
        if self.is_ownership_claimed():
            current_owner = self.get_owner_phone()
            return (
                False,
                f"مالکیت قبلاً یک‌بار ثبت شده است ({current_owner}) و قابلیت تنظیم مالک قفل شده است.",
            )

        candidate_hash = hashlib.sha256(code.strip().encode("utf-8")).hexdigest()
        if not hashlib.compare_digest(candidate_hash, self.OWNER_CODE_SHA256):
            return False, "کد مالکیت نامعتبر است؛ این کد فقط در اختیار سازنده است."

        with self.conn:
            row = self.conn.execute(
                "SELECT meta_value FROM system_meta WHERE meta_key = 'owner_claimed'"
            ).fetchone()
            if row and row[0] == "1":
                return False, "مالکیت همین الان توسط کاربر دیگری ثبت شد."

            self.conn.execute(
                "UPDATE system_meta SET meta_value = ? WHERE meta_key = 'owner_phone'",
                (phone,),
            )
            self.conn.execute(
                "UPDATE system_meta SET meta_value = '1' WHERE meta_key = 'owner_claimed'",
            )
            self.conn.execute("UPDATE accounts SET is_owner = 1 WHERE phone = ?", (phone,))

        return True, "تایید شد! شما به‌عنوان اولین کاربر، مالک رسمی اپ شدید و این گزینه برای همیشه قفل شد."

    def is_owner(self, phone: str | None) -> bool:
        if not phone:
            return False
        row = self.conn.execute("SELECT is_owner FROM accounts WHERE phone = ?", (phone,)).fetchone()
        return bool(row and row[0])

    # ---------------- امنیت و تنظیمات ----------------

    def verify_four_passwords(self, phone: str, passwords: list[str]) -> bool:
        acc = self.get_account(phone)
        if not acc or not acc["impossible_security_enabled"]:
            return True
        stored_list = json.loads(acc["four_passwords_json"] or "[]")
        if len(stored_list) != 4 or len(passwords) != 4:
            return False
        return all(self._verify_secret(p, h) for p, h in zip(passwords, stored_list))

    def set_impossible_security(self, phone: str, enabled: bool, passwords: list[str]):
        hashes = [self._hash_secret(p) for p in passwords[:4]]
        self.conn.execute(
            "UPDATE accounts SET impossible_security_enabled = ?, four_passwords_json = ? WHERE phone = ?",
            (1 if enabled else 0, json.dumps(hashes), phone),
        )
        self.conn.commit()

    def bind_email_for_login(self, phone: str, email: str, enable_otp: bool = True):
        self.conn.execute(
            "UPDATE accounts SET email = ?, email_otp_login = ? WHERE phone = ?",
            (email.strip(), 1 if enable_otp else 0, phone),
        )
        self.conn.commit()

    def set_username(self, phone: str, username: str):
        self.conn.execute("UPDATE accounts SET username = ? WHERE phone = ?", (username.strip(), phone))
        self.conn.commit()

    def trigger_retry_password(self, phone: str) -> str:
        code = uuid.uuid4().hex[:6].upper()
        deadline = time.time() + 3600  # دقیقاً ۱ ساعت
        self.conn.execute(
            "UPDATE accounts SET retry_active = 1, retry_deadline = ?, retry_code_hash = ? WHERE phone = ?",
            (deadline, self._hash_secret(code), phone),
        )
        self.conn.commit()
        return code

    def confirm_retry_code(self, phone: str, code: str) -> tuple[bool, str]:
        acc = self.get_account(phone)
        if not acc:
            return False, "حساب یافت نشد."
        if acc["permanently_locked"]:
            return False, "حساب برای همیشه مسدود است."
        if time.time() > acc["retry_deadline"]:
            self.conn.execute(
                "UPDATE accounts SET permanently_locked = 1, retry_active = 0 WHERE phone = ?",
                (phone,),
            )
            self.conn.commit()
            return False, "مهلت ۱ ساعته تمام شد؛ اکانت برای همیشه مسدود شد."
        if self._verify_secret(code.strip().upper(), acc["retry_code_hash"]):
            self.conn.execute(
                "UPDATE accounts SET retry_active = 0, retry_deadline = 0 WHERE phone = ?",
                (phone,),
            )
            self.conn.commit()
            return True, "کد تایید شد و وضعیت نفوذ غیرفعال شد."
        return False, "کد اشتباه است."

    def set_hide_phone(self, phone: str, hidden: bool):
        self.conn.execute("UPDATE accounts SET hide_phone = ? WHERE phone = ?", (1 if hidden else 0, phone))
        self.conn.commit()

    def delete_account(self, phone: str):
        self.conn.execute("DELETE FROM accounts WHERE phone = ?", (phone,))
        self.conn.commit()

    def set_appearance(self, phone: str, font_name: str, theme_name: str):
        self.conn.execute(
            "UPDATE accounts SET font_name = ?, theme_name = ? WHERE phone = ?",
            (font_name, theme_name, phone),
        )
        self.conn.commit()
