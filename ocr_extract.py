#!/usr/bin/env python3
"""
OCR 全量提取《新大学法语1》内容
逐页处理，每次只保留一张临时图片，节省磁盘空间
"""

import subprocess
import os
import sys
import json
import re
import time

PDF = "/Users/quella/Documents/Quella's Life/ComputerScience/First_CC/新大学法语1（第三版）.pdf"
OUTDIR = "/Users/quella/Documents/Quella's Life/ComputerScience/First_CC"
RAW_TEXT_FILE = os.path.join(OUTDIR, "textbook_raw.txt")
# Leptonica 无法处理含单引号的路径，临时图片文件用不含特殊字符的目录
WORK_DIR = "/Users/quella/Downloads"
TOTAL_PAGES = 234
TESSDATA = "/opt/homebrew/bin/tesseract"
PDFTOPPM = "/opt/homebrew/bin/pdftoppm"

def ocr_page(page_num):
    """提取单页为TIFF，OCR后删除图片，返回识别文本

    临时文件放在 WORK_DIR（无特殊字符），避免 Leptonica 无法处理含单引号路径的问题。
    """
    img_prefix = os.path.join(WORK_DIR, f"fr_ocr_p{page_num}")
    img_path = f"{img_prefix}-{page_num:03d}.tif"
    ocr_prefix = os.path.join(WORK_DIR, f"fr_ocr_p{page_num}_out")
    text_path = ocr_prefix + ".txt"

    try:
        subprocess.run(
            [PDFTOPPM, "-f", str(page_num), "-l", str(page_num),
             "-r", "200", "-tiff", PDF, img_prefix],
            check=True, capture_output=True
        )

        if not os.path.exists(img_path):
            return ""

        subprocess.run(
            [TESSDATA, img_path, ocr_prefix, "-l", "fra+chi_sim"],
            capture_output=True, text=True
        )

        text = open(text_path, encoding="utf-8").read() if os.path.exists(text_path) else ""

        for f in [img_path, text_path]:
            if os.path.exists(f):
                os.remove(f)

        return text
    except Exception as e:
        for f in [img_path, text_path]:
            if os.path.exists(f):
                os.remove(f)
        print(f"  [错误] 第{page_num}页: {e}", file=sys.stderr)
        return ""


def run_ocr():
    """主流程：OCR所有页面，保存原始文本"""
    print(f"开始OCR，共{TOTAL_PAGES}页...")
    start_time = time.time()

    with open(RAW_TEXT_FILE, "w", encoding="utf-8") as f:
        for page in range(1, TOTAL_PAGES + 1):
            print(f"\r处理第 {page}/{TOTAL_PAGES} 页...", end="", flush=True)
            text = ocr_page(page)
            f.write(f"\n\n===PAGE {page}===\n")
            f.write(text)
            f.flush()

    elapsed = time.time() - start_time
    print(f"\n完成！耗时 {elapsed:.0f} 秒，原始文本已保存到 textbook_raw.txt")


def parse_vocabulary(raw_text):
    """从原始OCR文本中提取单词表

    教材词汇格式（三种）：
      1. libre [libr] adj. 有空的；自由的       （含音标）
      2. nuit n.f. 夜；夜间                    （无音标，标准格式）
      3. avoir [avwar] v.t. 有                 （含音标，无空格）
    """
    vocabulary = []
    seen = set()
    lines = raw_text.split('\n')

    # 法语单词字符集（含特殊字符、逗号空格后缀如 "français, e"）
    fr_word = r"[a-zA-Zàâäéèêëîïôùûüç'\-]+(?:,\s*[a-zA-Zàâäéèêëîïôùûüç]+)?"
    # 词性标记（宽松匹配，覆盖 n.m. / n.f. / n.m.pl. / v.t. / v.i. / v.pr. / adj. 等）
    pos = r"(?:n\.(?:[mf]\.)?(?:pl\.)?|v\.(?:[tip]\.)?(?:indir\.)?|adj\.|adv\.|prép\.|conj\.|art\.|pron\.|interj\.|num\.|loc\.)"

    # 格式1：单词 [音标] 词性 中文
    p1 = re.compile(rf'^({fr_word})\s+\[.+?\]\s+({pos})\s*(.+)$')
    # 格式2：单词 词性 中文（无音标）
    p2 = re.compile(rf'^({fr_word})\s+({pos})\s*(.+)$')

    for line in lines:
        line = line.strip()
        if not line or len(line) < 5:
            continue

        m = p1.match(line) or p2.match(line)
        if not m:
            continue

        word = m.group(1).strip()
        pos_tag = m.group(2).strip()
        meaning = m.group(3).strip()

        # 释义必须含中文字符（排除误识别的练习题等）
        if not re.search(r'[一-鿿]', meaning):
            continue

        key = word.lower().split(',')[0].strip()
        if key in seen or len(key) < 2:
            continue
        seen.add(key)

        entry = {"word": word, "pos": pos_tag, "meaning": meaning}
        ipa_m = re.search(r'\[(.+?)\]', line)
        if ipa_m:
            entry["ipa"] = ipa_m.group(1)
        vocabulary.append(entry)

    return vocabulary


def parse_grammar(raw_text):
    """从原始OCR文本中提取语法要点

    策略：全文逐行扫描，追踪是否在 GRAMMAIRE 区内（跨页面也不重置）。
    GRAMMAIRE 区由 GRAMMAIRE 标题开启，由 TEXTE/EXERCICE 等主标题关闭。
    页面边界 ===PAGE=== 不关闭语法区，语法内容可以跨多页。
    """
    roman_prefix = r'(?:I{1,3}V?|VI{0,3}|IX?|Il|Ill|lll|lV|Vl{1,3})'

    # 语法概念词干白名单（兼容单复数变形）
    grammar_kw_re = re.compile(
        r'\b(nom|articl|verb|adjectif|adverb|pronom|préposi|conjonct|'
        r'négat|interrogat|impérat|indicatif|express|emplo|accord|'
        r'formation|temps|passé|présent|futur|imparfait|conditionn|'
        r'subjonctif|infinitif|particip|genre|nombr|pluriel|singuli|'
        r'sujet|complém|attribut|phrase|proposi|possessif|démonstr|'
        r'relatif|indéfini|défini|partitif|contract|conjugais|transitif|'
        r'pronomin|bilan|ordinal|numéral|féminin|masculin|préposit)\b',
        re.IGNORECASE
    )

    exercise_re = re.compile(
        r'^(Complétez|Mettez|Posez|Classez|Lisez|Répondez|Transformez'
        r'|Conjuguez|Choisissez|Cochez|Reliez|Écrivez|Faites|Donnez'
        r'|Trouvez|Traduisez|Rédigez|Racontez|Soulignez|Remplacez'
        r'|Accordez|Identifiez|Indiquez|Récitez|Réécrivez)',
        re.IGNORECASE
    )

    # 语法标题格式模式
    title_fmt_re = re.compile(
        rf'^(?:{roman_prefix}\.|\d+\.|le |la |les |l\')\s*.{{5,90}}$'
    )

    # 退出语法区的标题（注意：===PAGE 不在此列，语法可跨页）
    exit_re = re.compile(
        r'^(TEXTE|PHONÉTIQUE|PHONETIQUE|EXERCICE|Sons et lettres|'
        r'CONNAÎTRE PLUS|CONNAITRE PLUS|DOCUMENT|CONVERSATION)',
        re.IGNORECASE
    )

    grammar_points = []
    seen_titles = set()
    current_point = None
    in_grammar = False

    for line in raw_text.split('\n'):
        line = line.strip()
        if not line or line.startswith('===PAGE'):
            continue

        # 进入语法区（GRAMMAIRE 后可能紧跟语法标题，需继续处理当前行）
        if re.match(r'^GRAMMAIRE', line, re.IGNORECASE):
            in_grammar = True
            # 剥掉 GRAMMAIRE 前缀，如果后面还有内容就继续处理
            line = re.sub(r'^GRAMMAIRE\s*', '', line, flags=re.IGNORECASE).strip()
            if not line:
                continue
            # 否则继续处理剩余内容（不 continue）

        # 退出语法区（遇到其他主段落标题，但不包括 ===PAGE）
        if in_grammar and exit_re.match(line):
            in_grammar = False

        if not in_grammar:
            continue

        # 剥离编号前缀以检测练习题动词
        bare = re.sub(rf'^(?:\d+|{roman_prefix})\.\s*', '', line).strip()
        if exercise_re.match(bare):
            continue

        # 识别语法标题
        is_title = title_fmt_re.match(line) and grammar_kw_re.search(line)

        if is_title:
            if current_point:
                key = current_point["title"][:50]
                if key not in seen_titles:
                    seen_titles.add(key)
                    grammar_points.append(current_point)
            current_point = {"title": line, "content": [], "examples": []}
        elif current_point and len(line) > 5:
            if re.search(r'[一-鿿]', line) and re.search(r'[a-zA-Zàâäéèêë]', line):
                current_point["examples"].append(line)
            elif len(line) > 8:
                current_point["content"].append(line)

    if current_point:
        key = current_point["title"][:50]
        if key not in seen_titles:
            grammar_points.append(current_point)

    return grammar_points


def parse_lessons(raw_text):
    """按课次分组内容

    教材结构：
      COURS D'INITIATION   → 预备课（lesson_id: "initiation"）
      COURS ÉLÉMENTAIRE    → 基础课各课（lesson_id: "1", "2", ...）
    每课包含：TEXTE(A/B), Vocabulaire, Notes, Grammaire, Exercices, Connaitre Plus
    """
    lessons = {}
    current_id = "initiation"
    lesson_pattern = re.compile(
        r'LEÇON\s+(\d+)|Leçon\s+(\d+)',
        re.IGNORECASE
    )

    pages = raw_text.split('===PAGE ')
    for page_block in pages:
        # 检测是否进入新的一课
        m = lesson_pattern.search(page_block)
        if m:
            current_id = m.group(1) or m.group(2)

        if current_id not in lessons:
            lessons[current_id] = {
                "lesson_num": current_id,
                "title": "",
                "dialogue_a": [],
                "dialogue_b": [],
                "vocabulary_lines": [],
                "grammar_raw": [],
                "notes": [],
                "pages": []
            }

        # 记录原始页内容（用于后续精细解析）
        lessons[current_id]["pages"].append(page_block[:1500])

        # 提取课题标题
        title_m = re.search(r'(?:LEÇON\s+\d+\s+)([^\n]+)', page_block, re.IGNORECASE)
        if title_m and not lessons[current_id]["title"]:
            lessons[current_id]["title"] = title_m.group(1).strip()

    return lessons


def build_json():
    """解析原始文本，生成结构化JSON数据"""
    if not os.path.exists(RAW_TEXT_FILE):
        print("未找到 textbook_raw.txt，请先运行 OCR")
        return

    print("读取OCR原始文本...")
    with open(RAW_TEXT_FILE, encoding="utf-8") as f:
        raw_text = f.read()

    print("提取词汇...")
    vocabulary = parse_vocabulary(raw_text)
    print(f"  找到 {len(vocabulary)} 个词条")

    print("提取语法要点...")
    grammar = parse_grammar(raw_text)
    print(f"  找到 {len(grammar)} 个语法点")

    print("按课次分组...")
    lessons = parse_lessons(raw_text)
    print(f"  共 {len(lessons)} 课")

    # 为每个词汇推断它属于哪一课（基于在原始文本中出现的位置）
    for entry in vocabulary:
        word = entry["word"]
        # 在原始文本中搜索词汇出现的页面范围
        page_match = re.search(rf'===PAGE (\d+)===.*?{re.escape(word)}', raw_text, re.DOTALL)
        if page_match:
            entry["_page"] = int(page_match.group(1))

    output = {
        "source": "新大学法语1（第三版）",
        "extracted_at": time.strftime("%Y-%m-%d"),
        "total_lessons": len(lessons),
        "total_vocabulary": len(vocabulary),
        "total_grammar_points": len(grammar),
        "vocabulary": vocabulary,
        "grammar": grammar,
        "lessons": {
            k: {k2: v2 for k2, v2 in v.items() if k2 != "pages"}
            for k, v in lessons.items()
        }
    }

    out_path = os.path.join(OUTDIR, "textbook_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 结构化数据已保存到 textbook_data.json")
    print(f"词汇数量: {len(vocabulary)}")
    print(f"语法点数: {len(grammar)}")
    print(f"课次数量: {len(lessons)}")

    # 打印前10个词汇预览
    print("\n词汇预览（前10条）:")
    for v in vocabulary[:10]:
        print(f"  {v['word']} [{v.get('ipa','')}] {v['pos']} {v['meaning']}")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "ocr"

    if mode == "ocr":
        run_ocr()
    elif mode == "parse":
        build_json()
    elif mode == "all":
        run_ocr()
        build_json()
    else:
        print("用法: python3 ocr_extract.py [ocr|parse|all]")
        print("  ocr   — 提取所有页面文本（约20-30分钟）")
        print("  parse — 解析已有的 textbook_raw.txt")
        print("  all   — 完整流程")
