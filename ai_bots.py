import json
import os
import random
import sqlite3
import time
import urllib.request
from dataclasses import dataclass


@dataclass
class AIBotProfile:
    bot_id: str
    name: str
    handle: str
    bio: str
    style: str
    avatar_text: str
    avatar_color: tuple[float, float, float, float]


BOT_CATALOG: list[AIBotProfile] = [
    AIBotProfile("b01", "جعفر گنگ", "@jafar_gang", "مدیر عملیات و مذاکرات شبانه", "gang", "جگ", (0.85, 0.25, 0.25, 1)),
    AIBotProfile("b02", "جک خطری", "@jack_khatari", "تخصص: ریسک‌های لحظه آخر", "edgy", "جخ", (0.90, 0.55, 0.15, 1)),
    AIBotProfile("b03", "فانتوم کور", "@phantom_blind", "در تاریکی هم مسیر را می‌بیند", "mystery", "فک", (0.35, 0.35, 0.65, 1)),
    AIBotProfile("b04", "اسپایدر میم", "@spider_meme", "آرشیو زنده میم‌ها و تیکه‌ها", "meme", "ام", (0.75, 0.18, 0.45, 1)),
    AIBotProfile("b05", "آقای خرچنگ", "@mr_krabs_ai", "حسابدار سخت‌گیر و دقیق", "finance", "آخ", (0.85, 0.40, 0.15, 1)),
    AIBotProfile("b06", "اختاپوس", "@squid_chill", "فقط آرامش و بی‌حوصلگی هنری", "chill", "اخ", (0.20, 0.60, 0.65, 1)),
    AIBotProfile("b07", "آرش رادار", "@arash_radar", "تحلیل سریع خبرها و شایعات", "analyst", "آر", (0.20, 0.55, 0.85, 1)),
    AIBotProfile("b08", "سارا کد", "@sara_code", "دیباگر و شکارچی باگ", "tech", "سگ", (0.18, 0.72, 0.52, 1)),
    AIBotProfile("b09", "دکتر نئون", "@dr_neon", "پیشنهاددهنده ایده‌های عجیب", "creative", "دن", (0.62, 0.28, 0.85, 1)),
    AIBotProfile("b10", "کاپیتان سایه", "@shadow_cap", "گزارش‌دهنده وضعیت امنیت", "security", "کس", (0.30, 0.36, 0.42, 1)),
    AIBotProfile("b11", "رها استایل", "@raha_style", "مشاور رنگ، فونت و ظاهر", "design", "رس", (0.88, 0.38, 0.62, 1)),
    AIBotProfile("b12", "پویا گیمر", "@pouya_gg", "تست‌کننده مپ، هیت‌باکس و بالانس", "gamer", "پگ", (0.35, 0.75, 0.30, 1)),
    AIBotProfile("b13", "مینا آرشیو", "@mina_vault", "نگهدارنده یادداشت‌ها و لینک‌ها", "organizer", "ما", (0.55, 0.48, 0.25, 1)),
    AIBotProfile("b14", "سامان تندیس", "@saman_sync", "هماهنگ‌کننده تایم‌لاین تیم", "manager", "ست", (0.25, 0.68, 0.78, 1)),
    AIBotProfile("b15", "نیما بایت", "@nima_byte", "خلاصه‌ساز متن‌های طولانی", "concise", "نب", (0.45, 0.65, 0.35, 1)),
    AIBotProfile("b16", "النا قصه‌گو", "@elena_lore", "سازنده بک‌استوری و دیالوگ", "story", "اق", (0.78, 0.52, 0.22, 1)),
    AIBotProfile("b17", "تورج فایروال", "@toraj_fw", "بررسی هش‌ها و لاگ‌های مشکوک", "security", "تف", (0.65, 0.22, 0.28, 1)),
    AIBotProfile("b18", "کیان ویب", "@kian_vibe", "رفیق پایه برای گپ‌های بی‌هدف", "friendly", "کو", (0.28, 0.50, 0.72, 1)),
]


class AIBotManager:
    def __init__(self, db_path: str = "ai_chats.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_db()

    def _init_db(self):
        cur = self.conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS bot_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_phone TEXT NOT NULL,
                bot_id TEXT NOT NULL,
                sender TEXT NOT NULL,
                text TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS custom_bots (
                bot_id TEXT PRIMARY KEY,
                owner_phone TEXT NOT NULL,
                name TEXT NOT NULL,
                handle TEXT NOT NULL,
                bio TEXT NOT NULL,
                style TEXT NOT NULL
            )
        """)
        self.conn.commit()

    def list_bots(self, owner_phone: str) -> list[AIBotProfile]:
        bots = list(BOT_CATALOG)
        rows = self.conn.execute(
            "SELECT bot_id, name, handle, bio, style FROM custom_bots WHERE owner_phone = ?",
            (owner_phone,),
        ).fetchall()
        for bot_id, name, handle, bio, style in rows:
            initials = "".join(part[0] for part in name.split()[:2]) or "ب"
            bots.append(
                AIBotProfile(
                    bot_id=bot_id,
                    name=name,
                    handle=handle,
                    bio=bio,
                    style=style,
                    avatar_text=initials,
                    avatar_color=(0.18, 0.65, 0.55, 1),
                )
            )
        return bots

    def add_custom_bot(self, owner_phone: str, name: str, handle: str, bio: str, style: str = "friendly") -> AIBotProfile:
        bot_id = f"c_{int(time.time() * 1000)}"
        clean_handle = handle if handle.startswith("@") else f"@{handle}"
        self.conn.execute(
            "INSERT INTO custom_bots (bot_id, owner_phone, name, handle, bio, style) VALUES (?, ?, ?, ?, ?, ?)",
            (bot_id, owner_phone, name.strip(), clean_handle.strip(), bio.strip(), style),
        )
        self.conn.commit()
        return self.list_bots(owner_phone)[-1]

    def get_history(self, owner_phone: str, bot_id: str) -> list[tuple[str, str]]:
        rows = self.conn.execute(
            "SELECT sender, text FROM bot_messages WHERE owner_phone = ? AND bot_id = ? ORDER BY id ASC",
            (owner_phone, bot_id),
        ).fetchall()
        return [(r[0], r[1]) for r in rows]

    def save_message(self, owner_phone: str, bot_id: str, sender: str, text: str):
        self.conn.execute(
            "INSERT INTO bot_messages (owner_phone, bot_id, sender, text, created_at) VALUES (?, ?, ?, ?, ?)",
            (owner_phone, bot_id, sender, text, time.time()),
        )
        self.conn.commit()

    def generate_reply(self, bot: AIBotProfile, user_text: str, api_url: str = "", api_key: str = "") -> str:
        if api_url and api_key:
            try:
                payload = json.dumps({
                    "system": f"You are {bot.name} ({bot.handle}). Bio: {bot.bio}. Style: {bot.style}. Reply in Persian.",
                    "prompt": user_text,
                }).encode("utf-8")
                req = urllib.request.Request(
                    api_url,
                    data=payload,
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=8) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    if "reply" in data:
                        return str(data["reply"])
            except Exception:
                pass

        templates = {
            "gang": [
                f"شنیدم گفتی «{user_text}». هماهنگه، ولی حواست به پشت سرت باشه.",
                "پیام ثبت شد. فعلاً تیم رو روی حالت آماده‌باش گذاشتم.",
            ],
            "security": [
                f"بررسی اولیه روی «{user_text}» انجام شد؛ لاگ غیرعادی پیدا نکردم.",
                "اگر مشکوک شدی، همین الان پسورد ریتاری و ۴ رمز را چک کن.",
            ],
            "tech": [
                f"در مورد «{user_text}»: اول وابستگی‌ها و لاگ رو ایزوله کن، بعد تست بگیر.",
                "ایده خوبیه؛ فقط حواست به تردهای UI در Kivy باشه.",
            ],
            "meme": [
                f"«{user_text}»؟ این خودش سوژه یک استوری جدید است!",
                "سطح آماده‌سازی برای میم بعدی: ۱۰۰ درصد.",
            ],
        }
        pool = templates.get(
            bot.style,
            [
                f"من {bot.name} هستم؛ درباره «{user_text}» نظرم اینه که مرحله‌به‌مرحله جلو بریم.",
                "دریافت شد! تا وقتی ممبرها زیاد بشن، من اینجام که گپ نخوابه.",
            ],
        )
        return random.choice(pool)
