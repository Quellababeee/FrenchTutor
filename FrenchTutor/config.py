import os, json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 从 .env 加载环境变量（如果存在）
_env_path = os.path.join(BASE_DIR, ".env")
if os.path.exists(_env_path):
    with open(_env_path) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _v = _line.split("=", 1)
                os.environ.setdefault(_k.strip(), _v.strip())
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH  = os.path.join(BASE_DIR, "db", "user_data.db")
TEXTBOOK_JSON = os.path.join(
    os.path.dirname(BASE_DIR), "textbook_data.json"
)

# Claude API key — 优先从环境变量读取，其次从本地 key 文件
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

# 主题色（法国蓝系）
COLORS = {
    "bg":        "#1A1A2E",
    "sidebar":   "#16213E",
    "accent":    "#0066FF",
    "ai_bubble": "#0F3460",
    "user_bubble":"#1A6B3C",
    "text":      "#FFFFFF",
    "text_dim":  "#A0A8C0",
    "good":      "#28A745",
    "warn":      "#FFC107",
    "bad":       "#DC3545",
    "input_bg":  "#0D1B2A",
}

FONT_MAIN  = ("SF Pro Display", 14)
FONT_LARGE = ("SF Pro Display", 18, "bold")
FONT_SMALL = ("SF Pro Display", 12)
FONT_MONO  = ("SF Mono", 13)

# 加载教材数据
def load_textbook():
    if os.path.exists(TEXTBOOK_JSON):
        with open(TEXTBOOK_JSON, encoding="utf-8") as f:
            return json.load(f)
    return {"vocabulary": [], "grammar": [], "lessons": {}}
