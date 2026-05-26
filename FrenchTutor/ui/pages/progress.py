import customtkinter as ctk
from config import COLORS, FONT_LARGE, FONT_MAIN, FONT_SMALL
from db.database import get_conn

class ProgressPage(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color=COLORS["bg"], **kwargs)
        self.columnconfigure(0, weight=1)
        self._build()

    def _build(self):
        ctk.CTkLabel(
            self, text="📊 学习进度", font=FONT_LARGE,
            text_color=COLORS["text"]
        ).grid(row=0, column=0, pady=(24, 4), sticky="w", padx=30)

        stats = self._load_stats()

        # 统计卡片
        cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        cards_frame.grid(row=1, column=0, sticky="ew", padx=24, pady=12)
        for i in range(3):
            cards_frame.columnconfigure(i, weight=1)

        card_data = [
            ("🗣 总对话次数", str(stats["total_sessions"]), "次"),
            ("💬 总消息数",   str(stats["total_messages"]), "条"),
            ("📚 覆盖场景数", str(stats["scenarios"]),      "个"),
        ]
        for col, (title, value, unit) in enumerate(card_data):
            card = ctk.CTkFrame(cards_frame, fg_color=COLORS["sidebar"], corner_radius=12)
            card.grid(row=0, column=col, padx=8, pady=0, sticky="ew")
            ctk.CTkLabel(card, text=title, font=FONT_SMALL,
                         text_color=COLORS["text_dim"]).pack(pady=(12,2))
            ctk.CTkLabel(card, text=f"{value} {unit}", font=FONT_LARGE,
                         text_color=COLORS["accent"]).pack(pady=(0,12))

        # 场景使用分布
        ctk.CTkLabel(
            self, text="场景练习分布", font=FONT_MAIN,
            text_color=COLORS["text"]
        ).grid(row=2, column=0, pady=(16, 6), sticky="w", padx=30)

        scroll = ctk.CTkScrollableFrame(self, fg_color=COLORS["bg"], height=260)
        scroll.grid(row=3, column=0, sticky="ew", padx=24, pady=0)
        scroll.columnconfigure(0, weight=1)

        for sc_id, count, total in stats["by_scenario"]:
            pct = count / max(total, 1)
            row_f = ctk.CTkFrame(scroll, fg_color=COLORS["sidebar"], corner_radius=8)
            row_f.pack(fill="x", pady=4)
            row_f.columnconfigure(1, weight=1)
            ctk.CTkLabel(row_f, text=sc_id, font=FONT_SMALL,
                         text_color=COLORS["text"], width=120).grid(
                row=0, column=0, padx=12, pady=8, sticky="w")
            bar = ctk.CTkProgressBar(row_f, height=14, corner_radius=7,
                                     fg_color=COLORS["input_bg"],
                                     progress_color=COLORS["accent"])
            bar.set(pct)
            bar.grid(row=0, column=1, padx=8, pady=8, sticky="ew")
            ctk.CTkLabel(row_f, text=f"{count}次", font=FONT_SMALL,
                         text_color=COLORS["text_dim"], width=40).grid(
                row=0, column=2, padx=12, pady=8)

        # 词汇按钮
        ctk.CTkButton(
            self, text="📖 查看教材词汇表（457词）",
            font=FONT_MAIN, fg_color=COLORS["ai_bubble"],
            hover_color=COLORS["accent"], height=40,
            command=self._show_vocab
        ).grid(row=4, column=0, padx=24, pady=20, sticky="w")

    def _load_stats(self):
        conn = get_conn()
        total_sessions = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        total_messages = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE role='user'"
        ).fetchone()[0]
        by_sc = conn.execute("""
            SELECT scenario_id, COUNT(*) as cnt,
                   (SELECT COUNT(*) FROM conversations) as total
            FROM conversations GROUP BY scenario_id ORDER BY cnt DESC
        """).fetchall()
        scenarios = len(by_sc)
        conn.close()
        return {
            "total_sessions":  total_sessions,
            "total_messages":  total_messages,
            "scenarios":       scenarios,
            "by_scenario":     [(r[0], r[1], r[2]) for r in by_sc],
        }

    def _show_vocab(self):
        from config import load_textbook
        tb = load_textbook()
        vocab = tb.get("vocabulary", [])

        win = ctk.CTkToplevel(self)
        win.title("教材词汇表")
        win.geometry("680x560")
        win.configure(fg_color=COLORS["bg"])

        ctk.CTkLabel(win, text=f"《新大学法语1》词汇表 — 共 {len(vocab)} 词",
                     font=FONT_MAIN, text_color=COLORS["text"]).pack(pady=12)

        scroll = ctk.CTkScrollableFrame(win, fg_color=COLORS["bg"])
        scroll.pack(fill="both", expand=True, padx=16, pady=(0,16))

        for v in vocab:
            ipa = f" [{v['ipa']}]" if v.get("ipa") else ""
            line = f"{v['word']}{ipa}  {v['pos']}  {v['meaning']}"
            ctk.CTkLabel(scroll, text=line, font=("SF Mono", 12),
                         text_color=COLORS["text"], anchor="w").pack(
                fill="x", padx=8, pady=1)
