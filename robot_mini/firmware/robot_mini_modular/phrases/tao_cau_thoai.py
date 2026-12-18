#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tạo câu thoại tiếng Việt thu sẵn cho chế độ mất mạng của robot mini.

Chạy trên máy có internet:  python tao_cau_thoai.py
Cần: pip install edge-tts gTTS  và  ffmpeg trong PATH.
Ưu tiên giọng edge-tts (Hoài My); mạng chặn máy chủ Microsoft thì
tự chuyển sang gTTS (giọng Google) — bản .wav kèm repo tạo bằng gTTS
vì máy dựng bị chặn edge-tts, nghe thử trước khi dùng bán hàng.
Kết quả: ../data/phrases/*.wav (16kHz, mono, 16-bit) — nạp vào LittleFS
của robot bằng PlatformIO `pio run -t uploadfs` (thư mục data/ cạnh
sketch) hoặc plugin ESP32 LittleFS Data Upload của Arduino IDE.
Robot phát các file này khi mất mạng; chưa nạp thì phát bíp thay thế.
"""
import asyncio
import os
import subprocess
import sys

PHRASES = {
    "chao": "Xin chào, mình là robot mini đây.",
    "mat_mang": "Mất mạng rồi, mình chờ nối lại nhé.",
    "cho_noi_lai": "Có mạng lại rồi, mình gửi câu bạn vừa nói đây.",
    "da_luu": "Mình đã lưu câu nói, có mạng mình trả lời ngay.",
    "chua_hieu": "Mình chưa nghe rõ, bạn nói lại giúp mình nhé.",
}
VOICE = "vi-VN-HoaiMyNeural"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "data", "phrases")


async def make_one(name, text):
    mp3 = os.path.join(OUT_DIR, name + ".mp3")
    wav = os.path.join(OUT_DIR, name + ".wav")
    try:
        import edge_tts
        await edge_tts.Communicate(text, VOICE).save(mp3)
    except Exception as e:
        print(f"edge-tts loi ({e}), chuyen sang gTTS...")
        from gtts import gTTS
        gTTS(text, lang="vi").save(mp3)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3,
                    "-ar", "16000", "-ac", "1", "-sample_fmt", "s16", wav],
                   check=True)
    os.remove(mp3)
    print(f"OK {wav} ({os.path.getsize(wav)} byte) - {text}")


async def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, text in PHRASES.items():
        await make_one(name, text)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"Loi tao cau thoai: {e}")
        print("Kiem tra: da pip install edge-tts chua, ffmpeg co trong PATH chua, "
              "may co internet khong.")
        sys.exit(1)
