import customtkinter as ctk
from config import COLORS, FONT_MAIN, FONT_SMALL, FONT_LARGE

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

NAV_ITEMS = [
    ("🗣", "对话练习", "conversation"),
    ("📊", "我的进度", "progress"),
    ("⚙️", "设置",    "settings"),
]

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("FrenchTutor — 法语口语练习")
        self.geometry("1280x800")
        self.minsize(900, 600)
        self.configure(fg_color=COLORS["bg"])

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._pages = {}
        self._active = None

        self._build_sidebar()
        self._build_main()
        self._switch("conversation")

    # ── 侧边栏 ──────────────────────────────────────────────

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, fg_color=COLORS["sidebar"],
                               width=200, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.rowconfigure(10, weight=1)

        # Logo
        ctk.CTkLabel(
            sidebar, text="🇫🇷 FrenchTutor",
            font=FONT_LARGE, text_color=COLORS["text"]
        ).grid(row=0, column=0, padx=16, pady=(24, 4), sticky="w")

        ctk.CTkLabel(
            sidebar, text="法语口语练习助手",
            font=FONT_SMALL, text_color=COLORS["text_dim"]
        ).grid(row=1, column=0, padx=16, pady=(0, 20), sticky="w")

        ctk.CTkFrame(sidebar, fg_color=COLORS["input_bg"],
                     height=1).grid(row=2, column=0, sticky="ew", padx=12, pady=4)

        # 导航按钮
        self._nav_btns = {}
        for i, (icon, label, page_id) in enumerate(NAV_ITEMS):
            btn = ctk.CTkButton(
                sidebar,
                text=f"  {icon}  {label}",
                font=FONT_MAIN, anchor="w",
                fg_color="transparent", text_color=COLORS["text_dim"],
                hover_color=COLORS["ai_bubble"],
                height=44, corner_radius=8,
                command=lambda pid=page_id: self._switch(pid)
            )
            btn.grid(row=3+i, column=0, padx=10, pady=3, sticky="ew")
            self._nav_btns[page_id] = btn

        # 底部提示
        ctk.CTkLabel(
            sidebar,
            text="教材：新大学法语1\n词汇：457词",
            font=FONT_SMALL, text_color=COLORS["text_dim"],
            justify="left"
        ).grid(row=99, column=0, padx=16, pady=16, sticky="sw")

    # ── 主内容区 ────────────────────────────────────────────

    def _build_main(self):
        self._main = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=0)
        self._main.grid(row=0, column=1, sticky="nsew")
        self._main.columnconfigure(0, weight=1)
        self._main.rowconfigure(0, weight=1)

    def _get_page(self, page_id):
        if page_id not in self._pages:
            if page_id == "conversation":
                from ui.pages.conversation import ConversationPage
                self._pages[page_id] = ConversationPage(self._main)
            elif page_id == "progress":
                from ui.pages.progress import ProgressPage
                self._pages[page_id] = ProgressPage(self._main)
            elif page_id == "settings":
                from ui.pages.settings import SettingsPage
                self._pages[page_id] = SettingsPage(self._main)
            self._pages[page_id].grid(row=0, column=0, sticky="nsew")
        return self._pages[page_id]

    def _switch(self, page_id):
        if self._active:
            self._pages[self._active].grid_remove()
            self._nav_btns[self._active].configure(
                fg_color="transparent", text_color=COLORS["text_dim"]
            )
        page = self._get_page(page_id)
        page.grid()
        self._nav_btns[page_id].configure(
            fg_color=COLORS["ai_bubble"], text_color=COLORS["text"]
        )
        self._active = page_id

        # 进度页每次打开时刷新
        if page_id == "progress":
            for w in page.winfo_children():
                w.destroy()
            page._build()
