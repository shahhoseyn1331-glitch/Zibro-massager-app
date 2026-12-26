from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.switch import Switch
from kivy.uix.textinput import TextInput

from ai_bots import AIBotManager
from invite import build_invite_link
from owner_client import OwnerLockClient
from storage import SecureStore
from themes import FONTS, THEMES


class SafeChatRoot(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=12, spacing=10, **kwargs)
        self.store = SecureStore()
        self.bot_manager = AIBotManager()
        self.owner_client = OwnerLockClient()
        self.current_phone: str | None = None
        self.active_bot_id: str | None = None
        self.show_auth_screen()

    def _clear_and_set_bg(self, theme_name: str = "Midnight"):
        self.clear_widgets()
        Window.clearcolor = THEMES.get(theme_name, THEMES["Midnight"])["bg"]

    def _notify(self, title: str, msg: str):
        box = BoxLayout(orientation="vertical", padding=12, spacing=10)
        lbl = Label(text=msg, halign="center", valign="middle")
        lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - 12, None)))
        box.add_widget(lbl)
        btn = Button(text="باشه", size_hint_y=None, height=44)
        popup = Popup(title=title, content=box, size_hint=(0.85, 0.35))
        btn.bind(on_release=popup.dismiss)
        box.add_widget(btn)
        popup.open()

    def _font_for_account(self, acc: dict | None) -> str:
        if not acc:
            return FONTS["Default"]
        return FONTS.get(acc.get("font_name") or "Default", FONTS["Default"])

    def _sync_owner_from_server(self):
        ok_srv, claimed, owner_phone = self.owner_client.get_status()
        if ok_srv:
            self.store.sync_owner_state(claimed, owner_phone)

    # ---------------- ورود / ثبت‌نام ----------------

    def show_auth_screen(self):
        self._clear_and_set_bg("Midnight")
        self.add_widget(Label(text="ورود / ثبت‌نام با شماره", size_hint_y=None, height=48))

        self.phone_in = TextInput(
            hint_text="شماره موبایل (مثلاً 0912...)",
            multiline=False,
            size_hint_y=None,
            height=48,
        )
        self.pass_in = TextInput(
            hint_text="رمز عبور اصلی",
            password=True,
            multiline=False,
            size_hint_y=None,
            height=48,
        )
        self.p1_in = TextInput(
            hint_text="رمز ۱ (امنیت غیرممکن - در صورت فعال بودن)",
            password=True,
            multiline=False,
            size_hint_y=None,
            height=44,
        )
        self.p2_in = TextInput(hint_text="رمز ۲", password=True, multiline=False, size_hint_y=None, height=44)
        self.p3_in = TextInput(hint_text="رمز ۳", password=True, multiline=False, size_hint_y=None, height=44)
        self.p4_in = TextInput(hint_text="رمز ۴", password=True, multiline=False, size_hint_y=None, height=44)

        for w in (self.phone_in, self.pass_in, self.p1_in, self.p2_in, self.p3_in, self.p4_in):
            self.add_widget(w)

        btn_login = Button(text="ادامه / ورود به تنظیمات", size_hint_y=None, height=52)
        btn_login.bind(on_release=self.on_auth_submit)
        self.add_widget(btn_login)

    def on_auth_submit(self, *_):
        phone = self.phone_in.text.strip()
        pw = self.pass_in.text
        if not phone or not pw:
            self._notify("خطا", "شماره و رمز عبور را وارد کنید.")
            return

        ok, msg = self.store.register_or_login(phone, pw)
        if not ok:
            self._notify("عدم دسترسی", msg)
            return

        acc = self.store.get_account(phone)
        if acc and acc["impossible_security_enabled"]:
            four = [self.p1_in.text, self.p2_in.text, self.p3_in.text, self.p4_in.text]
            if not self.store.verify_four_passwords(phone, four):
                self._notify("امنیت غیرممکن", "هر ۴ رمز امنیتی باید درست وارد شوند.")
                return

        self.current_phone = phone
        self.show_settings_screen()

    # ---------------- تنظیمات ----------------

    def show_settings_screen(self):
        self._sync_owner_from_server()

        acc = self.store.get_account(self.current_phone)
        theme_name = acc["theme_name"] if acc else "Midnight"
        font_path = self._font_for_account(acc)
        owner_mode = self.store.is_owner(self.current_phone)
        self._clear_and_set_bg(theme_name)

        top = BoxLayout(size_hint_y=None, height=46, spacing=8)
        btn_add_acc = Button(text="افزودن اکانت جدید", font_name=font_path)
        btn_add_acc.bind(on_release=lambda *_: self.show_auth_screen())
        owner_badge = " [مالک]" if owner_mode else ""
        top.add_widget(Label(text=f"تنظیمات | {self.current_phone}{owner_badge}", font_name=font_path))
        top.add_widget(btn_add_acc)
        self.add_widget(top)

        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", spacing=10, size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))

        # دکمه ورود به سیستم بات‌های هوشمند
        btn_bots = Button(
            text="چت با بات‌های هوشمند (۱۸+ بات و ساخت بات شخصی)",
            size_hint_y=None,
            height=50,
            font_name=font_path,
        )
        btn_bots.bind(on_release=lambda *_: self.show_bots_list_screen())
        box.add_widget(btn_bots)

        # تنظیم مالک (همگام با سرور + قفل یک‌بارمصرف)
        ownership_claimed = self.store.is_ownership_claimed()
        if not ownership_claimed:
            box.add_widget(
                Label(
                    text="--- تنظیم مالک (فقط یک‌بار قابل اجراست) ---",
                    size_hint_y=None,
                    height=34,
                    font_name=font_path,
                )
            )
            owner_code_in = TextInput(
                hint_text="کد مالکیت را وارد کنید",
                password=True,
                multiline=False,
                size_hint_y=None,
                height=44,
            )
            btn_owner = Button(text="تایید و ثبت مالک رسمی", size_hint_y=None, height=44, font_name=font_path)
            btn_owner.bind(on_release=lambda *_: self._claim_owner(owner_code_in.text))
            box.add_widget(owner_code_in)
            box.add_widget(btn_owner)
        else:
            owner_phone = self.store.get_owner_phone()
            box.add_widget(
                Label(
                    text=f"مالکیت رسمی قبلاً قفل شده است ({owner_phone})",
                    size_hint_y=None,
                    height=36,
                    font_name=font_path,
                )
            )

        if owner_mode:
            btn_all_chats = Button(
                text="مشاهده کل سیستم چت (دسترسی کامل مالک)",
                size_hint_y=None,
                height=48,
                font_name=font_path,
            )
            btn_all_chats.bind(on_release=lambda *_: self.show_all_chats_screen())
            box.add_widget(btn_all_chats)

        # ۱. امنیت غیرممکن
        box.add_widget(
            Label(
                text="--- امنیت و حریم خصوصی: امنیت غیرممکن (۴ رمز) ---",
                size_hint_y=None,
                height=34,
                font_name=font_path,
            )
        )
        imp_sw = Switch(active=bool(acc["impossible_security_enabled"]), size_hint_y=None, height=36)
        imp_row = BoxLayout(size_hint_y=None, height=40)
        imp_row.add_widget(Label(text="فعال‌سازی امنیت غیرممکن", font_name=font_path))
        imp_row.add_widget(imp_sw)
        box.add_widget(imp_row)

        four_inputs = [
            TextInput(hint_text=f"رمز امنیتی {i}", password=True, multiline=False, size_hint_y=None, height=42)
            for i in range(1, 5)
        ]
        for ti in four_inputs:
            box.add_widget(ti)

        btn_save_4 = Button(text="ذخیره ۴ رمز امنیت غیرممکن", size_hint_y=None, height=44, font_name=font_path)
        btn_save_4.bind(on_release=lambda *_: self._save_four(imp_sw.active, [t.text for t in four_inputs]))
        box.add_widget(btn_save_4)

        # ۲. ثبت ایمیل برای ورود ایمیلی
        email_in = TextInput(
            text=acc["email"] or "",
            hint_text="ایمیل برای ارسال کد ورود (به‌جای پیامک)",
            multiline=False,
            size_hint_y=None,
            height=44,
        )
        btn_email = Button(text="پین و ثبت ایمیل ورود", size_hint_y=None, height=44, font_name=font_path)
        btn_email.bind(on_release=lambda *_: self._bind_email(email_in.text))
        box.add_widget(email_in)
        box.add_widget(btn_email)

        # ۳. یوزرنیم
        user_in = TextInput(
            text=acc["username"] or "",
            hint_text="ساخت / تغییر یوزرنیم",
            multiline=False,
            size_hint_y=None,
            height=44,
        )
        btn_user = Button(text="ذخیره یوزرنیم", size_hint_y=None, height=44, font_name=font_path)
        btn_user.bind(on_release=lambda *_: self._save_username(user_in.text))
        box.add_widget(user_in)
        box.add_widget(btn_user)

        # ۴. پسورد ریتاری (مهلت ۱ ساعته برای مسدودی دائمی)
        btn_retry = Button(
            text="فعال‌سازی پسورد ریتاری (ارسال کد به ایمیل - مهلت ۱ ساعت)",
            size_hint_y=None,
            height=46,
            font_name=font_path,
        )
        btn_retry.bind(on_release=self._activate_retry)
        retry_code_in = TextInput(hint_text="کد ارسالی به ایمیل را وارد کنید", multiline=False, size_hint_y=None, height=44)
        btn_confirm_retry = Button(text="تایید کد ریتاری و لغو مسدودی", size_hint_y=None, height=44, font_name=font_path)
        btn_confirm_retry.bind(on_release=lambda *_: self._confirm_retry(retry_code_in.text))
        box.add_widget(btn_retry)
        box.add_widget(retry_code_in)
        box.add_widget(btn_confirm_retry)

        # ۵. مخفی کردن شماره و حذف اکانت
        hide_row = BoxLayout(size_hint_y=None, height=40)
        hide_sw = Switch(active=bool(acc["hide_phone"]))
        hide_sw.bind(active=lambda _, val: self.store.set_hide_phone(self.current_phone, val))
        hide_row.add_widget(Label(text="مخفی کردن شماره", font_name=font_path))
        hide_row.add_widget(hide_sw)
        box.add_widget(hide_row)

        btn_delete = Button(text="حذف دائمی اکانت", size_hint_y=None, height=46, font_name=font_path)
        btn_delete.bind(on_release=self._delete_acc)
        box.add_widget(btn_delete)

        # ۶. فونت و نویسه
        box.add_widget(Label(text="--- فونت و نویسه ---", size_hint_y=None, height=34, font_name=font_path))
        font_spinner = Spinner(
            text=acc["font_name"] or "Default",
            values=list(FONTS.keys()),
            size_hint_y=None,
            height=44,
        )
        box.add_widget(font_spinner)

        # ۷. طرح‌ها و زیبایی‌ها
        box.add_widget(Label(text="--- طرح‌ها و زیبایی‌ها ---", size_hint_y=None, height=34, font_name=font_path))
        theme_spinner = Spinner(
            text=acc["theme_name"] or "Midnight",
            values=list(THEMES.keys()),
            size_hint_y=None,
            height=44,
        )
        btn_appearance = Button(text="اعمال فونت و طرح", size_hint_y=None, height=44, font_name=font_path)
        btn_appearance.bind(on_release=lambda *_: self._apply_appearance(font_spinner.text, theme_spinner.text))
        box.add_widget(theme_spinner)
        box.add_widget(btn_appearance)

        # ۸. ساخت لینک معرف
        box.add_widget(Label(text="--- ساخت لینک معرف ---", size_hint_y=None, height=34, font_name=font_path))
        mode_spinner = Spinner(text="کوتاه", values=["کوتاه", "رمزی", "شخصی‌سازی"], size_hint_y=None, height=44)
        invite_out = TextInput(text="", readonly=True, multiline=False, size_hint_y=None, height=44)
        btn_invite = Button(text="تولید لینک معرف", size_hint_y=None, height=44, font_name=font_path)
        btn_invite.bind(
            on_release=lambda *_: setattr(invite_out, "text", build_invite_link(self.current_phone, mode_spinner.text))
        )
        box.add_widget(mode_spinner)
        box.add_widget(btn_invite)
        box.add_widget(invite_out)

        scroll.add_widget(box)
        self.add_widget(scroll)

    # ---------------- نمای کل سیستم چت (فقط مالک) ----------------

    def show_all_chats_screen(self):
        if not self.store.is_owner(self.current_phone):
            self._notify("عدم دسترسی", "فقط مالک اصلی به کل سیستم چت دسترسی دارد.")
            return

        acc = self.store.get_account(self.current_phone)
        theme_name = acc["theme_name"] if acc else "Midnight"
        font_path = self._font_for_account(acc)
        self._clear_and_set_bg(theme_name)

        top = BoxLayout(size_hint_y=None, height=46, spacing=8)
        btn_back = Button(text="بازگشت به تنظیمات", size_hint_x=0.45, font_name=font_path)
        btn_back.bind(on_release=lambda *_: self.show_settings_screen())
        top.add_widget(btn_back)
        top.add_widget(Label(text="کل سیستم چت (نمایش مالک)", font_name=font_path))
        self.add_widget(top)

        scroll = ScrollView()
        list_box = BoxLayout(orientation="vertical", spacing=6, size_hint_y=None)
        list_box.bind(minimum_height=list_box.setter("height"))

        rows = self.bot_manager.get_all_messages(limit=200)
        if not rows:
            list_box.add_widget(
                Label(text="هیچ پیامی در سیستم ثبت نشده است.", size_hint_y=None, height=44, font_name=font_path)
            )
        else:
            for owner_phone, bot_id, sender, text in rows:
                lbl = Label(
                    text=f"[{owner_phone} -> {bot_id}] {sender}: {text}",
                    size_hint_y=None,
                    height=52,
                    halign="left",
                    valign="middle",
                    font_name=font_path,
                )
                lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - 8, None)))
                list_box.add_widget(lbl)

        scroll.add_widget(list_box)
        self.add_widget(scroll)

    # ---------------- بات‌های هوشمند ----------------

    def show_bots_list_screen(self):
        acc = self.store.get_account(self.current_phone)
        theme_name = acc["theme_name"] if acc else "Midnight"
        font_path = self._font_for_account(acc)
        self._clear_and_set_bg(theme_name)

        top = BoxLayout(size_hint_y=None, height=46, spacing=8)
        btn_back = Button(text="بازگشت به تنظیمات", size_hint_x=0.45, font_name=font_path)
        btn_back.bind(on_release=lambda *_: self.show_settings_screen())
        top.add_widget(btn_back)
        top.add_widget(Label(text="بات‌های آماده چت", font_name=font_path))
        self.add_widget(top)

        c_name = TextInput(hint_text="نام بات شخصی", multiline=False, size_hint_y=None, height=40)
        c_handle = TextInput(hint_text="آیدی (مثلاً @my_bot)", multiline=False, size_hint_y=None, height=40)
        c_bio = TextInput(hint_text="بیو / شخصیت کوتاه", multiline=False, size_hint_y=None, height=40)
        btn_create = Button(text="ساخت بات شخصی جدید", size_hint_y=None, height=42, font_name=font_path)

        def _create_bot(*_):
            if not c_name.text.strip():
                self._notify("خطا", "نام بات را وارد کنید.")
                return
            bot = self.bot_manager.add_custom_bot(
                self.current_phone,
                c_name.text,
                c_handle.text or "@custom_bot",
                c_bio.text or "بات شخصی کاربر",
            )
            self.active_bot_id = bot.bot_id
            self.show_bot_chat_screen()

        btn_create.bind(on_release=_create_bot)
        for w in (c_name, c_handle, c_bio, btn_create):
            self.add_widget(w)

        scroll = ScrollView()
        list_box = BoxLayout(orientation="vertical", spacing=8, size_hint_y=None)
        list_box.bind(minimum_height=list_box.setter("height"))

        for bot in self.bot_manager.list_bots(self.current_phone):
            row = BoxLayout(size_hint_y=None, height=64, spacing=8)
            avatar = Button(text=bot.avatar_text, size_hint_x=0.2, background_color=bot.avatar_color)
            info = Button(
                text=f"{bot.name} ({bot.handle})\n{bot.bio}",
                halign="left",
                valign="middle",
                font_name=font_path,
            )
            info.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - 12, None)))

            def _open_bot(_inst, bid=bot.bot_id):
                self.active_bot_id = bid
                self.show_bot_chat_screen()

            avatar.bind(on_release=_open_bot)
            info.bind(on_release=_open_bot)
            row.add_widget(avatar)
            row.add_widget(info)
            list_box.add_widget(row)

        scroll.add_widget(list_box)
        self.add_widget(scroll)

    def show_bot_chat_screen(self):
        acc = self.store.get_account(self.current_phone)
        theme_name = acc["theme_name"] if acc else "Midnight"
        font_path = self._font_for_account(acc)
        self._clear_and_set_bg(theme_name)

        bots = {b.bot_id: b for b in self.bot_manager.list_bots(self.current_phone)}
        bot = bots.get(self.active_bot_id)
        if not bot:
            self.show_bots_list_screen()
            return

        top = BoxLayout(size_hint_y=None, height=46, spacing=8)
        btn_back = Button(text="لیست بات‌ها", size_hint_x=0.35, font_name=font_path)
        btn_back.bind(on_release=lambda *_: self.show_bots_list_screen())
        top.add_widget(btn_back)
        top.add_widget(Label(text=f"{bot.avatar_text} | {bot.name} ({bot.handle})", font_name=font_path))
        self.add_widget(top)

        scroll = ScrollView()
        msg_box = BoxLayout(orientation="vertical", spacing=6, size_hint_y=None)
        msg_box.bind(minimum_height=msg_box.setter("height"))

        for sender, text in self.bot_manager.get_history(self.current_phone, bot.bot_id):
            prefix = "شما" if sender == "user" else bot.name
            lbl = Label(
                text=f"{prefix}: {text}",
                size_hint_y=None,
                height=52,
                halign="left",
                valign="middle",
                font_name=font_path,
            )
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - 8, None)))
            msg_box.add_widget(lbl)

        scroll.add_widget(msg_box)
        self.add_widget(scroll)

        bottom = BoxLayout(size_hint_y=None, height=48, spacing=6)
        msg_in = TextInput(hint_text="پیام بنویسید...", multiline=False)
        btn_send = Button(text="ارسال", size_hint_x=0.25, font_name=font_path)

        def _send(*_):
            txt = msg_in.text.strip()
            if not txt:
                return
            self.bot_manager.save_message(self.current_phone, bot.bot_id, "user", txt)
            reply = self.bot_manager.generate_reply(bot, txt)
            self.bot_manager.save_message(self.current_phone, bot.bot_id, "bot", reply)
            msg_in.text = ""
            self.show_bot_chat_screen()

        btn_send.bind(on_release=_send)
        bottom.add_widget(msg_in)
        bottom.add_widget(btn_send)
        self.add_widget(bottom)

    # ---------------- اکشن‌های تنظیمات ----------------

    def _claim_owner(self, code: str):
        phone = self.current_phone or ""
        ok, status_code, msg = self.owner_client.claim(phone, code)
        if ok:
            self.store.sync_owner_state(True, phone)
            self._notify("تنظیم مالک", f"{msg}\nتوجه: این کد فقط در اختیار سازنده است.")
            self.show_settings_screen()
            return

        if status_code == 409:
            ok_srv, claimed, owner_phone = self.owner_client.get_status()
            self.store.sync_owner_state(claimed if ok_srv else True, owner_phone)
            self._notify("قفل مالکیت", msg)
            self.show_settings_screen()
            return

        self._notify("تنظیم مالک", msg)

    def _save_four(self, enabled: bool, pws: list[str]):
        if enabled and any(not p for p in pws):
            self._notify("خطا", "هر ۴ رمز متفاوت را پر کنید.")
            return
        self.store.set_impossible_security(self.current_phone, enabled, pws)
        self._notify("ثبت شد", "تنظیمات امنیت غیرممکن ذخیره شد.")

    def _bind_email(self, email: str):
        if "@" not in email:
            self._notify("خطا", "ایمیل معتبر وارد کنید.")
            return
        self.store.bind_email_for_login(self.current_phone, email, True)
        self._notify("ثبت شد", "ایمیل روی حساب پین شد؛ از این پس کد ورود به‌جای پیامک به ایمیل ارسال می‌شود.")

    def _save_username(self, username: str):
        self.store.set_username(self.current_phone, username)
        self._notify("ثبت شد", "یوزرنیم ذخیره شد.")

    def _activate_retry(self, *_):
        code = self.store.trigger_retry_password(self.current_phone)
        self._notify("پسورد ریتاری فعال شد", f"مهلت ۱ ساعت شروع شد. کد تست: {code}")

    def _confirm_retry(self, code: str):
        ok, msg = self.store.confirm_retry_code(self.current_phone, code)
        self._notify("نتیجه", msg)

    def _delete_acc(self, *_):
        self.store.delete_account(self.current_phone)
        self.current_phone = None
        self.active_bot_id = None
        self.show_auth_screen()

    def _apply_appearance(self, font_name: str, theme_name: str):
        self.store.set_appearance(self.current_phone, font_name, theme_name)
        self.show_settings_screen()


class SafeChatApp(App):
    def build(self):
        return SafeChatRoot()


if __name__ == "__main__":
    SafeChatApp().run()
