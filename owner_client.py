import json
import os
import urllib.error
import urllib.request


def load_api_url() -> str:
    env_url = os.getenv("SAFECHAT_API_URL", "").strip()
    if env_url:
        return env_url.rstrip("/")

    cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                url = str(data.get("api_url", "")).strip()
                if url:
                    return url.rstrip("/")
        except Exception:
            pass

    return ""


class OwnerLockClient:
    def __init__(self, base_url: str | None = None, timeout: float = 6.0):
        resolved = (base_url if base_url is not None else load_api_url()).strip().rstrip("/")
        self.base_url = resolved
        self.timeout = timeout

    def is_configured(self) -> bool:
        return self.base_url.startswith("https://") or self.base_url.startswith("http://127.0.0.1")

    def get_status(self) -> tuple[bool, bool, str]:
        """برمی‌گرداند: (ok_from_server, claimed, owner_phone)"""
        if not self.is_configured():
            return False, False, ""

        url = f"{self.base_url}/api/owner/status"
        try:
            with urllib.request.urlopen(url, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return True, bool(data.get("claimed", False)), str(data.get("owner_phone", ""))
        except Exception:
            return False, False, ""

    def claim(self, phone: str, code: str) -> tuple[bool, int, str]:
        """برمی‌گرداند: (success, status_code, message)"""
        if not self.is_configured():
            return False, 0, "آدرس واقعی سرور در config.json تنظیم نشده است."

        url = f"{self.base_url}/api/owner/claim"
        body = json.dumps({"phone": phone.strip(), "code": code.strip()}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return True, resp.status, str(data.get("message", "مالکیت ثبت شد."))
        except urllib.error.HTTPError as err:
            detail = err.reason
            try:
                payload = json.loads(err.read().decode("utf-8"))
                detail = payload.get("detail", detail)
            except Exception:
                pass
            return False, err.code, str(detail)
        except Exception as exc:
            return False, 0, f"خطای ارتباط با سرور: {exc}"
 