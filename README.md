# FrenchTutor — 法语口语练习桌面应用

A desktop French conversation practice app powered by Claude AI, built around the vocabulary and grammar from *新大学法语1（第三版）*.

## Features

- **6 conversation scenarios**: café, self-introduction, shopping, directions, restaurant, hotel
- **Claude AI tutor**: real-time French conversation with translation, grammar notes, and new word highlights
- **Text-to-speech**: French pronunciation via gTTS + pygame
- **Progress tracking**: session history, scenario stats, full vocabulary browser (457 words)
- **Textbook integration**: vocabulary and grammar extracted from 新大学法语1（第三版）

## Project Structure

```
First_CC/
├── FrenchTutor/
│   ├── main.py                    # Entry point
│   ├── config.py                  # Colors, fonts, API key loading
│   ├── data/scenarios.py          # 6 practice scenarios
│   ├── db/database.py             # SQLite conversation history
│   ├── services/
│   │   ├── conversation_engine.py # Claude API integration
│   │   └── tts_service.py         # Text-to-speech
│   └── ui/
│       ├── app.py                 # Main window + sidebar
│       ├── components/chat_bubble.py
│       └── pages/
│           ├── conversation.py    # Main chat page
│           ├── progress.py        # Stats & vocabulary browser
│           └── settings.py        # API key & about
├── ocr_extract.py                 # OCR pipeline for textbook PDF
├── textbook_data.json             # 457 vocab words, 14 grammar points
└── FrenchTutor_Design.md          # Full UI/architecture design doc
```

## Setup

```bash
pip install anthropic customtkinter gtts pygame pillow
cd FrenchTutor
echo "ANTHROPIC_API_KEY=your_key_here" > .env
python main.py
```

## Textbook Data

The `textbook_data.json` was extracted via OCR from the 234-page scanned PDF using `ocr_extract.py` (tesseract with `fra+chi_sim` language packs). It contains:
- 457 vocabulary entries with IPA, part of speech, and Chinese definitions
- 14 grammar points
- 10 lesson titles mapped to conversation scenarios
