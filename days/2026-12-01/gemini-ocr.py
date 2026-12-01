#!/usr/bin/env python3
"""Handwriting OCR via Gemini vision — engine #3 for ocr_fa.
Key: read from ~/workspace/telegram-gemini-bot/bot.env (GEMINI_API_KEY), never printed.
Usage: gemini_ocr.py <image> [image2 ...]  (run with the telegram-gemini-bot venv python)
"""
import os, sys

def load_key():
    env_path = os.path.expanduser("~/workspace/telegram-gemini-bot/bot.env")
    with open(env_path) as f:
        for line in f:
            if line.startswith("GEMINI_API_KEY="):
                return line.strip().split("=", 1)[1]
    raise SystemExit("GEMINI_API_KEY not found in bot.env")

PROMPT = (
    "این عکس، دست‌نویس فارسی روی کاغذ است. متن را دقیقاً و خط‌به‌خط بازنویسی کن. "
    "قواعد: چیزی از خودت اضافه نکن و توضیح نده؛ هر کلمه یا بخشی که واقعاً خوانا نیست را با [ناخوانا] جایگزین کن؛ "
    "فرمول‌ها، اعداد و نمادهای لاتین/ریاضی را دقیقاً همان‌طور که نوشته شده‌اند بیاور؛ "
    "ترتیب خطوط و پاراگراف‌ها را حفظ کن. فقط متن بازنویسی‌شده را برگردان."
)

MODELS = ["gemini-flash-latest", "gemini-flash-lite-latest"]

def transcribe(client, types, path):
    data = open(path, "rb").read()
    mime = "image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "image/png"
    last = None
    for model in MODELS:
        try:
            r = client.models.generate_content(
                model=model,
                contents=[PROMPT, types.Part.from_bytes(data=data, mime_type=mime)],
            )
            if r.text:
                return r.text
        except Exception as e:
            last = e
    raise SystemExit(f"Gemini failed: {last}")

if __name__ == "__main__":
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=load_key(),
                          http_options=types.HttpOptions(api_version="v1beta"))
    for path in sys.argv[1:]:
        print(f"########## {os.path.basename(path)}")
        print(transcribe(client, types, path))
        print()
