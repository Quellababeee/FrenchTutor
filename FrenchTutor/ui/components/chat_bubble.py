import customtkinter as ctk
from config import COLORS, FONT_MAIN, FONT_SMALL

class ChatBubble(ctk.CTkFrame):
    """单条对话气泡（AI 或用户）。"""

    def __init__(self, parent, role: str, fr_text: str, zh_text: str = "",
                 grammar_note: str = "", new_word: dict = None,
                 on_speak=None, **kwargs):
        is_user = (role == "user")
        bg = COLORS["user_bubble"] if is_user else COLORS["ai_bubble"]
        super().__init__(parent, fg_color=bg, corner_radius=12, **kwargs)

        self.columnconfigure(0, weight=1)

        # 法语正文
        fr_label = ctk.CTkLabel(
            self, text=fr_text,
            font=FONT_MAIN, text_color=COLORS["text"],
            wraplength=520, justify="left" if not is_user else "right",
            anchor="w"
        )
        fr_label.grid(row=0, column=0, padx=14, pady=(10, 2), sticky="ew")

        row_idx = 1

        # 中文翻译（AI 专用）
        if zh_text and not is_user:
            zh_label = ctk.CTkLabel(
                self, text=zh_text,
                font=FONT_SMALL, text_color=COLORS["text_dim"],
                wraplength=520, justify="left", anchor="w"
            )
            zh_label.grid(row=row_idx, column=0, padx=14, pady=(0, 4), sticky="ew")
            row_idx += 1

        # 语法提示
        if grammar_note:
            note = ctk.CTkLabel(
                self, text=f"📝 {grammar_note}",
                font=FONT_SMALL, text_color=COLORS["warn"],
                wraplength=520, justify="left", anchor="w"
            )
            note.grid(row=row_idx, column=0, padx=14, pady=(0, 4), sticky="ew")
            row_idx += 1

        # 新词提示
        if new_word:
            nw = ctk.CTkLabel(
                self, text=f"✨ 新词：{new_word['word']} — {new_word['meaning']}",
                font=FONT_SMALL, text_color=COLORS["good"],
                wraplength=520, justify="left", anchor="w"
            )
            nw.grid(row=row_idx, column=0, padx=14, pady=(0, 4), sticky="ew")
            row_idx += 1

        # 播放按钮（AI 气泡）
        if not is_user and on_speak:
            speak_btn = ctk.CTkButton(
                self, text="🔊", width=36, height=26,
                fg_color="transparent", hover_color=COLORS["sidebar"],
                font=FONT_SMALL, text_color=COLORS["text_dim"],
                command=lambda t=fr_text: on_speak(t)
            )
            speak_btn.grid(row=row_idx, column=0, padx=10, pady=(0, 6), sticky="e")
