import json, re
import anthropic
from config import ANTHROPIC_API_KEY, load_textbook

_client = None

def _get_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    return _client

_textbook = load_textbook()

def _build_grammar_context(lesson_num=None):
    """从教材提取语法提示，注入 system prompt。"""
    if not _textbook["grammar"]:
        return ""
    points = [g["title"] for g in _textbook["grammar"][:8]]
    return "\n已学语法要点（遇到相关错误时提示）：" + "；".join(points)

def chat(scenario, history: list, user_input: str, lesson_num=None) -> dict:
    """
    发送对话请求给 Claude，返回结构化响应：
    {
      "reply":        法语回复,
      "translation":  中文翻译,
      "grammar_note": 语法提示（可为空）,
      "new_word":     {"word": ..., "meaning": ...} 或 None
    }
    """
    system = scenario["system_prompt"] + _build_grammar_context(lesson_num)
    system += (
        "\n\n请始终以以下 JSON 格式回复（不要加 markdown 代码块）：\n"
        '{"reply":"法语回复","translation":"中文翻译","grammar_note":"语法提示或null","new_word":null}'
        "\n如果有语法错误，grammar_note 写纠正内容；没有则为 null。"
        "\nnew_word 如果引入了新词汇，写 {\"word\":\"xxx\",\"meaning\":\"xxx\"}，否则为 null。"
    )

    messages = []
    for row in history:
        messages.append({"role": row["role"], "content": row["content_fr"]})
    messages.append({"role": "user", "content": user_input})

    try:
        resp = _get_client().messages.create(
            model="claude-sonnet-4-6",
            max_tokens=512,
            system=system,
            messages=messages,
        )
        raw = resp.content[0].text.strip()
        # 尝试解析 JSON
        data = json.loads(raw)
        return {
            "reply":        data.get("reply", raw),
            "translation":  data.get("translation", ""),
            "grammar_note": data.get("grammar_note") or "",
            "new_word":     data.get("new_word"),
        }
    except json.JSONDecodeError:
        # 纯文本回退：从文本提取翻译（括号内中文）
        zh = ""
        m = re.search(r'[（(]([^\)）]+)[）)]', raw)
        if m:
            zh = m.group(1)
        return {"reply": raw, "translation": zh, "grammar_note": "", "new_word": None}
    except Exception as e:
        return {"reply": f"[错误: {e}]", "translation": "", "grammar_note": "", "new_word": None}
