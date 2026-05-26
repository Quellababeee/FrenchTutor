import os, threading, tempfile
from gtts import gTTS
import pygame

pygame.mixer.init()
_lock = threading.Lock()

def speak(text: str, lang: str = "fr"):
    """在后台线程播放法语 TTS，不阻塞 UI。"""
    def _play():
        with _lock:
            try:
                tts = gTTS(text=text, lang=lang, slow=False)
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False,
                                                  dir="/Users/quella/Downloads") as f:
                    path = f.name
                tts.save(path)
                pygame.mixer.music.load(path)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    pygame.time.wait(100)
                os.remove(path)
            except Exception as e:
                print(f"TTS error: {e}")
    threading.Thread(target=_play, daemon=True).start()

def stop():
    pygame.mixer.music.stop()
