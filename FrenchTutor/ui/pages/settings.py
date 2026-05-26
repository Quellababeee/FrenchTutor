import customtkinter as ctk
import anthropic
from config import COLORS, FONT_LARGE, FONT_MAIN, FONT_SMALL
import config

class SettingsPage(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color=COLORS["bg"], **kwargs)
        self.columnconfigure(0, weight=1)
        self._build()

    def _build(self):
        ctk.CTkLabel(
            self, text="⚙️ 设置", font=FONT_LARGE,
            text_color=COLORS["text"]
        ).grid(row=0, column=0, pady=(24, 16), sticky="w", padx=30)

        # API Key
        section = self._section("Claude API Key")
        section.grid(row=1, column=0, padx=24, pady=8, sticky="ew")

        self._key_var = ctk.StringVar(value=config.ANTHROPIC_API_KEY or "")
        key_entry = ctk.CTkEntry(
            section, textvariable=self._key_var,
            show="*", font=FONT_MAIN,
            fg_color=COLORS["input_bg"], text_color=COLORS["text"],
            placeholder_text="sk-ant-...", height=40
        )
        key_entry.pack(fill="x", padx=12, pady=(4,8))

        self._status = ctk.CTkLabel(section, text="", font=FONT_SMALL,
                                    text_color=COLORS["text_dim"])
        self._status.pack(padx=12, pady=(0,4), anchor="w")

        ctk.CTkButton(
            section, text="保存并验证", font=FONT_MAIN,
            fg_color=COLORS["accent"], height=36,
            command=self._save_key
        ).pack(padx=12, pady=(0,12), anchor="w")

        # 关于
        about = self._section("关于 FrenchTutor")
        about.grid(row=2, column=0, padx=24, pady=8, sticky="ew")
        for line in [
            "版本：v1.0",
            "教材：《新大学法语1（第三版）》",
            "词汇数：457 个",
            "AI 模型：Claude claude-sonnet-4-6",
            "TTS 引擎：Google TTS（法语）",
        ]:
            ctk.CTkLabel(about, text=line, font=FONT_SMALL,
                         text_color=COLORS["text_dim"], anchor="w").pack(
                fill="x", padx=12, pady=2)
        ctk.CTkLabel(about, text="", font=FONT_SMALL).pack(pady=4)

    def _section(self, title):
        frame = ctk.CTkFrame(self, fg_color=COLORS["sidebar"], corner_radius=12)
        frame.columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text=title, font=FONT_MAIN,
                     text_color=COLORS["text"]).pack(
            padx=12, pady=(12,4), anchor="w")
        return frame

    def _save_key(self):
        key = self._key_var.get().strip()
        if not key:
            self._status.configure(text="⚠️ API Key 不能为空", text_color=COLORS["warn"])
            return
        self._status.configure(text="验证中…", text_color=COLORS["text_dim"])
        self.update()
        try:
            client = anthropic.Anthropic(api_key=key)
            client.messages.create(
                model="claude-haiku-4-5-20251001", max_tokens=10,
                messages=[{"role":"user","content":"ping"}]
            )
            config.ANTHROPIC_API_KEY = key
            self._status.configure(text="✅ API Key 有效，已保存", text_color=COLORS["good"])
        except Exception as e:
            self._status.configure(text=f"❌ 验证失败：{str(e)[:60]}",
                                   text_color=COLORS["bad"])
