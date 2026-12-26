# invite.py
import hashlib


def build_invite_link(phone: str, mode: str = "کوتاه") -> str:
    token = hashlib.sha256(phone.encode("utf-8")).hexdigest()[:8]
    modes = {
        "کوتاه": f"https://safechat.app/i/{token}",
        "رمزی": f"https://safechat.app/join?code=SEC-{token.upper()}",
        "شخصی‌سازی": f"https://safechat.app/u/{token}?ref=vip",
    }
    return modes.get(mode, modes["کوتاه"])
