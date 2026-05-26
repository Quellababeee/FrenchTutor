import threading
import customtkinter as ctk
from config import COLORS, FONT_MAIN, FONT_LARGE, FONT_SMALL
from ui.components.chat_bubble import ChatBubble
from services import tts_service, conversation_engine
from db.database import new_conversation, save_message, get_history, bump_daily_sessions
from data.scenarios import get_scenario, SCENARIOS


class ConversationPage(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color=COLORS["bg"], **kwargs)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._scenario = SCENARIOS[0]
        self._conv_id  = None
        self._history  = []
        self._thinking = False

        self._build_header()
        self._build_chat_area()
        self._build_tips_panel()
        self._build_input_bar()

        self._start_conversation()

    # ── 构建 UI ────────────────────────────────────────────────

    def _build_header(self):
        bar = ctk.CTkFrame(self, fg_color=COLORS["sidebar"], height=56)
        bar.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        bar.columnconfigure(1, weight=1)

        self._scenario_btn = ctk.CTkButton(
            bar, text=f"📍 {self._scenario['name']}",
            font=FONT_MAIN, fg_color=COLORS["accent"],
            command=self._show_scenario_picker, width=180, height=36
        )
        self._scenario_btn.grid(row=0, column=0, padx=14, pady=10)

        self._role_label = ctk.CTkLabel(
            bar, text=f"角色：{self._scenario['role_name']} — {self._scenario['role_desc']}",
            font=FONT_SMALL, text_color=COLORS["text_dim"]
        )
        self._role_label.grid(row=0, column=1, padx=10, pady=10, sticky="w")

        reset_btn = ctk.CTkButton(
            bar, text="重置", font=FONT_SMALL,
            fg_color="transparent", border_width=1,
            border_color=COLORS["text_dim"], text_color=COLORS["text_dim"],
            hover_color=COLORS["ai_bubble"], width=60, height=30,
            command=self._start_conversation
        )
        reset_btn.grid(row=0, column=2, padx=14, pady=10)

    def _build_chat_area(self):
        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color=COLORS["bg"], scrollbar_button_color=COLORS["sidebar"]
        )
        self._scroll.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        self._scroll.columnconfigure(0, weight=1)
        self._bubble_row = 0

    def _build_tips_panel(self):
        self._tips_frame = ctk.CTkFrame(self, fg_color=COLORS["sidebar"], height=80)
        self._tips_frame.grid(row=2, column=0, sticky="ew", padx=0, pady=0)
        self._tips_frame.columnconfigure(0, weight=1)
        self._render_tips()

    def _render_tips(self):
        for w in self._tips_frame.winfo_children():
            w.destroy()
        label = ctk.CTkLabel(
            self._tips_frame, text="💡 常用表达：",
            font=FONT_SMALL, text_color=COLORS["text_dim"]
        )
        label.grid(row=0, column=0, padx=14, pady=(6,2), sticky="w")

        inner = ctk.CTkFrame(self._tips_frame, fg_color="transparent")
        inner.grid(row=1, column=0, padx=10, pady=(0,8), sticky="w")

        for col, (fr, zh) in enumerate(self._scenario.get("tips", [])):
            btn = ctk.CTkButton(
                inner, text=f"{fr}（{zh}）",
                font=FONT_SMALL, fg_color=COLORS["input_bg"],
                text_color=COLORS["text"], hover_color=COLORS["accent"],
                height=28, corner_radius=14,
                command=lambda t=fr: self._fill_input(t)
            )
            btn.grid(row=0, column=col, padx=4, pady=0)

    def _build_input_bar(self):
        bar = ctk.CTkFrame(self, fg_color=COLORS["sidebar"], height=64)
        bar.grid(row=3, column=0, sticky="ew", padx=0, pady=0)
        bar.columnconfigure(0, weight=1)

        self._input = ctk.CTkEntry(
            bar, placeholder_text="用法语输入，或点击上方常用表达…",
            font=FONT_MAIN, fg_color=COLORS["input_bg"],
            text_color=COLORS["text"], border_color=COLORS["accent"],
            height=40
        )
        self._input.grid(row=0, column=0, padx=(14, 8), pady=12, sticky="ew")
        self._input.bind("<Return>", lambda e: self._send())

        self._send_btn = ctk.CTkButton(
            bar, text="发送 →", font=FONT_MAIN,
            fg_color=COLORS["accent"], hover_color="#0052CC",
            width=90, height=40, command=self._send
        )
        self._send_btn.grid(row=0, column=1, padx=(0, 14), pady=12)

    # ── 核心逻辑 ──────────────────────────────────────────────

    def _start_conversation(self):
        """开始（重置）对话。"""
        for w in self._scroll.winfo_children():
            w.destroy()
        self._bubble_row = 0
        self._history = []

        self._conv_id = new_conversation(self._scenario["id"])
        bump_daily_sessions()

        opening_fr = self._scenario["opening"]
        opening_zh = self._scenario.get("opening_zh", "")
        self._add_bubble("assistant", opening_fr, opening_zh)
        save_message(self._conv_id, "assistant", opening_fr, opening_zh)
        self._history.append({"role": "assistant", "content_fr": opening_fr})
        tts_service.speak(opening_fr)

    def _send(self):
        text = self._input.get().strip()
        if not text or self._thinking:
            return
        self._input.delete(0, "end")
        self._add_bubble("user", text)
        save_message(self._conv_id, "user", text)
        self._history.append({"role": "user", "content_fr": text})
        self._set_thinking(True)
        threading.Thread(target=self._fetch_reply, args=(text,), daemon=True).start()

    def _fetch_reply(self, user_text):
        result = conversation_engine.chat(
            self._scenario, self._history[:-1], user_text
        )
        self.after(0, self._on_reply, result)

    def _on_reply(self, result):
        self._set_thinking(False)
        fr = result["reply"]
        zh = result["translation"]
        gn = result.get("grammar_note", "")
        nw = result.get("new_word")
        self._add_bubble("assistant", fr, zh, grammar_note=gn, new_word=nw)
        save_message(self._conv_id, "assistant", fr, zh, gn)
        self._history.append({"role": "assistant", "content_fr": fr})
        tts_service.speak(fr)

    # ── 辅助 ──────────────────────────────────────────────────

    def _add_bubble(self, role, fr_text, zh_text="",
                    grammar_note="", new_word=None):
        is_user = (role == "user")
        bubble = ChatBubble(
            self._scroll, role=role,
            fr_text=fr_text, zh_text=zh_text,
            grammar_note=grammar_note, new_word=new_word,
            on_speak=tts_service.speak
        )
        padx = (80, 10) if is_user else (10, 80)
        bubble.grid(
            row=self._bubble_row, column=0,
            sticky="ew", padx=padx, pady=5
        )
        self._bubble_row += 1
        self._scroll.after(100, lambda: self._scroll._parent_canvas.yview_moveto(1.0))

    def _fill_input(self, text):
        self._input.delete(0, "end")
        self._input.insert(0, text)
        self._input.focus()

    def _set_thinking(self, thinking):
        self._thinking = thinking
        self._send_btn.configure(
            text="思考中…" if thinking else "发送 →",
            state="disabled" if thinking else "normal"
        )

    def _show_scenario_picker(self):
        picker = ScenarioPicker(self, on_select=self._switch_scenario)
        picker.grab_set()

    def _switch_scenario(self, scenario):
        self._scenario = scenario
        self._scenario_btn.configure(text=f"📍 {scenario['name']}")
        self._role_label.configure(
            text=f"角色：{scenario['role_name']} — {scenario['role_desc']}"
        )
        self._render_tips()
        self._start_conversation()


class ScenarioPicker(ctk.CTkToplevel):
    """场景选择弹窗。"""

    def __init__(self, parent, on_select, **kwargs):
        super().__init__(parent, **kwargs)
        self.title("选择场景")
        self.geometry("520x400")
        self.configure(fg_color=COLORS["bg"])
        self._on_select = on_select

        ctk.CTkLabel(
            self, text="选择一个口语练习场景",
            font=FONT_LARGE, text_color=COLORS["text"]
        ).pack(pady=16)

        scroll = ctk.CTkScrollableFrame(self, fg_color=COLORS["bg"])
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        for sc in SCENARIOS:
            stars = "★" * sc["difficulty"] + "☆" * (3 - sc["difficulty"])
            row = ctk.CTkFrame(scroll, fg_color=COLORS["sidebar"], corner_radius=10)
            row.pack(fill="x", pady=5)
            row.columnconfigure(1, weight=1)

            ctk.CTkLabel(
                row, text=sc["name"], font=FONT_MAIN,
                text_color=COLORS["text"]
            ).grid(row=0, column=0, padx=14, pady=10, sticky="w")

            ctk.CTkLabel(
                row, text=f"难度 {stars}  |  {sc['category']}",
                font=FONT_SMALL, text_color=COLORS["text_dim"]
            ).grid(row=0, column=1, padx=10, pady=10, sticky="w")

            ctk.CTkButton(
                row, text="选择", font=FONT_SMALL,
                fg_color=COLORS["accent"], width=70, height=30,
                command=lambda s=sc: self._pick(s)
            ).grid(row=0, column=2, padx=14, pady=10)

    def _pick(self, scenario):
        self._on_select(scenario)
        self.destroy()
