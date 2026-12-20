"""Do toc do nhan dang giong noi tung nha cung cap tren may that.

Chay: python do_stt.py [file.wav] [so_lan]
Khong co file.wav thi dung cau mau dong san (giong doc may, neu co).
Doc khoa tu .env canh server. In bang giay tung luot + trung binh:
Groq Whisper (nghe thuan), Gemini (nghe+nghi gop), Meta (neu co key).
"""
import io
import math
import struct
import sys
import time
import wave

from robot_server import ai_provider, config, tts


def sample_wav(seconds=3.0, rate=16000):
    """Tieng beep giong noi gia lap co im lang dau/cuoi nhu ghi am that."""
    samples = [0] * int(rate * 0.58)
    for i in range(int(rate * seconds)):
        t = i / rate
        samples.append(int(6000 * math.sin(2 * math.pi * 220 * t)
                           * (0.6 + 0.4 * math.sin(2 * math.pi * 3 * t))))
    samples += [0] * int(rate * 0.45)
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return out.getvalue()


def bench(name, fn, rounds):
    times = []
    for i in range(rounds):
        t0 = time.time()
        try:
            heard = fn()
            dt = time.time() - t0
            times.append(dt)
            print(f"  luot {i + 1}: {dt:.2f}s  nghe: {str(heard)[:60]!r}")
        except Exception as e:
            print(f"  luot {i + 1}: LOI {e}")
    if times:
        print(f"  => {name}: trung binh {sum(times)/len(times):.2f}s, "
              f"nhanh nhat {min(times):.2f}s ({len(times)} luot)")
    return times


def main():
    wav = sample_wav()
    rounds = 3
    for arg in sys.argv[1:]:
        if arg.isdigit():
            rounds = int(arg)
        else:
            wav = open(arg, "rb").read()
    trimmed, sec_in, sec_out = ai_provider.trim_wav_silence(wav)
    print(f"Audio {sec_in:.2f}s, sau cat im lang {sec_out:.2f}s, "
          f"{rounds} luot/nha cung cap")
    if config.GROQ_API_KEY:
        print("Groq Whisper (nghe thuan):")
        bench("groq", lambda: ai_provider.GroqProvider()._transcribe(wav),
              rounds)
    else:
        print("Groq: chua co GROQ_API_KEY trong .env, bo qua")
    if config.API_KEY:
        print("Gemini (nghe+nghi gop, khong tach duoc STT):")
        import base64
        payload = {"contents": [{"parts": [
            {"inline_data": {"mime_type": "audio/wav",
                             "data": base64.b64encode(trimmed).decode()}},
            {"text": "Nghe va ghi lai nguyen van cau noi, chi tra loi "
                     "bang cau do."}]}],
            "generationConfig": {"temperature": 0, "maxOutputTokens": 256}}
        bench("gemini", lambda: tts.gemini_call(
            config.CHAT_MODEL, payload)["candidates"][0]["content"]
            ["parts"][0]["text"], rounds)
    else:
        print("Gemini: chua co GEMINI_API_KEY trong .env, bo qua")
    if config.MODEL_API_KEY:
        print("Meta Muse (nghe qua Groq Whisper neu co, khong thi "
              "input_audio): xem log [TIME] nghe khi noi that")
    else:
        print("Meta: chua co MODEL_API_KEY trong .env, bo qua")


if __name__ == "__main__":
    main()
