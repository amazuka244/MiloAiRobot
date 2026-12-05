"""MILO Desktop Pet - MILO lives on the screen, not just in the browser.

A small always-on-top friend that stands in a corner or wanders around
the desktop, like a real desktop assistant pet. Click it to chat; it
answers with the same brain (the local MILO server: /api/chat + /api/tts)
and the same neural voice as the web interface.

Runs on plain Python + tkinter (built into Windows Python) - no extra
libraries. If the MILO server is not running yet, the pet starts it.

Usage:
    python milo_desktop.py          (or double-click run_pet.bat)
    MILO.exe users: build MILODesktop.exe with MILODesktop.spec.
"""
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
import urllib.request

PORT = int(os.environ.get("MILO_PORT", "8765"))
BASE = f"http://127.0.0.1:{PORT}"
TRANSPARENT = "#010101"  # the "invisible" window colour
W, H = 230, 470  # sized for the full-body chameleon image


def post_json(path, payload, timeout=30):
    req = urllib.request.Request(
        BASE + path, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def get_json(path, timeout=5):
    with urllib.request.urlopen(BASE + path, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def server_alive():
    try:
        return bool(get_json("/api/status", timeout=3).get("ok"))
    except Exception:
        return False


def start_server():
    """Launch the MILO server in the background if it is not up yet."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(os.path.dirname(here), "MILO.py"),
        os.path.join(os.path.dirname(here), "backend", "server.py"),
    ]
    for path in candidates:
        if os.path.exists(path):
            creation = 0
            if sys.platform.startswith("win"):
                creation = subprocess.CREATE_NO_WINDOW
            subprocess.Popen([sys.executable, path],
                             creationflags=creation,
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            return True
    return False


class MiloPet:
    def __init__(self, root):
        self.root = root
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        try:
            # Windows: the window itself becomes see-through except the
            # character. Linux/X11 lacks this attribute - fall back to a
            # soft card background so the pet still works for testing.
            root.attributes("-transparentcolor", TRANSPARENT)
            self.transparent = True
        except tk.TclError:
            self.transparent = False
        bg = TRANSPARENT if self.transparent else "#e8f7ee"
        root.geometry(f"{W}x{H}+{root.winfo_screenwidth() - W - 24}+{root.winfo_screenheight() - H - 60}")
        self.canvas = tk.Canvas(root, width=W, height=H, bg=bg,
                                highlightthickness=0)
        self.canvas.pack()
        # Character image: the chameleon Richard chose (transparent PNG).
        # Falls back to the drawn face if the image is missing.
        self.photo = None
        self.photo_big = None
        here = os.path.dirname(os.path.abspath(__file__))
        for attr, name in (("photo", "milo-chameleon.png"),
                           ("photo_big", "milo-chameleon-big.png")):
            path = os.path.join(here, name)
            if os.path.exists(path):
                try:
                    setattr(self, attr, tk.PhotoImage(file=path))
                except Exception:
                    setattr(self, attr, None)
        self.state = "idle"      # idle | listening | speaking | happy | sad
        self.wandering = True
        self.target = None
        self.pause_until = time.time() + 2
        self.blink_until = 0
        self.next_blink = time.time() + 2.5
        self.bob = 0.0
        self.speaking_until = 0
        self.speech_proc = None
        self.drag = None
        self.chat_win = None
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_drop)
        self.canvas.bind("<Button-3>", self._on_right_click)
        self.menu = tk.Menu(root, tearoff=0)
        self.menu.add_command(label="💬 Trò chuyện với MILO", command=self.open_chat)
        self.menu.add_command(label="🌐 Mở giao diện đầy đủ", command=self.open_browser)
        self.menu.add_command(label="🚶 Đứng yên / Đi lang thang", command=self.toggle_wander)
        self.menu.add_separator()
        self.menu.add_command(label="❌ Cho MILO nghỉ (thoát)", command=root.destroy)
        self._tick()

    # ---------------- drawing ----------------
    def _draw(self):
        c = self.canvas
        c.delete("all")
        bob = int(math.sin(self.bob) * 3)
        if self.photo is not None:
            # Chameleon expressions (the image itself is static, so the
            # feeling comes from motion, size and a status line):
            # speaking = rhythmic pulse (swap to the bigger image),
            # happy = big bouncy hops, sad = low and slow, listening = lean in.
            if self.state == "speaking":
                img = self.photo_big if (self.photo_big and int(self.bob * 3) % 2 == 0) else self.photo
                wiggle = int(math.sin(self.bob * 2.2) * 4)
                c.create_image(W // 2 + wiggle, H // 2 + bob, image=img)
            elif self.state == "happy":
                hop = -abs(int(math.sin(self.bob * 2.4) * 16))
                c.create_image(W // 2, H // 2 + hop, image=self.photo)
            elif self.state == "sad":
                c.create_image(W // 2, H // 2 + 10 + bob // 2, image=self.photo)
            else:
                zoom = self.photo_big if (self.state == "listening" and self.photo_big) else self.photo
                c.create_image(W // 2, H // 2 + bob, image=zoom)
            mood = {"idle": "", "listening": "đang nghe…", "speaking": "đang nói…",
                    "happy": "đang vui!", "sad": "đang dỗi…"}[self.state]
            if mood:
                c.create_text(W // 2, H - 16, text=mood, font=("Segoe UI", 11, "bold"),
                              fill="#2f6b52")
            return
        cx, top = W // 2, 26 + bob
        now = time.time()
        blinking = now < self.blink_until
        # body
        c.create_oval(cx - 62, top + 138, cx + 62, top + 218, fill="#d9eafa", outline="")
        c.create_oval(cx - 20, top + 138, cx + 20, top + 162, fill="#4c83e6", outline="")
        c.create_text(cx, top + 176, text="M", font=("Segoe UI", 20, "bold"), fill="#ffffff")
        # arms
        c.create_oval(cx - 78, top + 148, cx - 58, top + 196, fill="#e8f2fc", outline="")
        c.create_oval(cx + 58, top + 148, cx + 78, top + 196, fill="#e8f2fc", outline="")
        # antenna + LED (colour follows state)
        led = {"idle": "#38b6cf", "listening": "#2fbf9b", "speaking": "#39c2ff",
               "happy": "#f272b6", "sad": "#5a7bd6"}[self.state]
        c.create_line(cx + 14, top - 6, cx + 26, top - 26, fill="#8fa3c0", width=4)
        c.create_oval(cx + 18, top - 36, cx + 34, top - 20, fill=led, outline="")
        # head
        c.create_oval(cx - 68, top, cx + 68, top + 148, fill="#ffe1c8", outline="")
        # hair
        c.create_arc(cx - 68, top - 8, cx + 68, top + 62, start=0, extent=180,
                     fill="#34435c", outline="")
        c.create_oval(cx - 66, top + 34, cx - 44, top + 62, fill="#34435c", outline="")
        c.create_oval(cx + 44, top + 34, cx + 66, top + 62, fill="#34435c", outline="")
        # ears
        c.create_oval(cx - 76, top + 62, cx - 62, top + 96, fill="#efbd9e", outline="")
        c.create_oval(cx + 62, top + 62, cx + 76, top + 96, fill="#efbd9e", outline="")
        # eyes
        eye_h = 4 if blinking else (18 if self.state == "happy" else 26)
        for ex in (cx - 30, cx + 30):
            c.create_oval(ex - 11, top + 66, ex + 11, top + 66 + eye_h,
                          fill="#ffffff", outline="")
            c.create_oval(ex - 6, top + 72, ex + 6, top + 84, fill="#354c70", outline="")
            c.create_oval(ex + 1, top + 73, ex + 5, top + 77, fill="#ffffff", outline="")
        # cheeks
        c.create_oval(cx - 56, top + 104, cx - 36, top + 114, fill="#ef9b91", outline="")
        c.create_oval(cx + 36, top + 104, cx + 56, top + 114, fill="#ef9b91", outline="")
        # mouth by state
        if self.state == "speaking":
            open_h = 6 + abs(math.sin(now * 14)) * 12
            c.create_oval(cx - 12, top + 118, cx + 12, top + 118 + open_h,
                          fill="#a95159", outline="")
        elif self.state == "happy":
            c.create_arc(cx - 18, top + 106, cx + 18, top + 134, start=200, extent=140,
                         outline="#a95159", width=4, style="arc")
        elif self.state == "sad":
            c.create_arc(cx - 14, top + 122, cx + 14, top + 142, start=20, extent=140,
                         outline="#a95159", width=4, style="arc")
        else:
            c.create_arc(cx - 16, top + 108, cx + 16, top + 132, start=200, extent=140,
                         outline="#a95159", width=4, style="arc")

    # ---------------- behaviour ----------------
    def _tick(self):
        now = time.time()
        self.bob += 0.09
        if now > self.next_blink:
            self.blink_until = now + 0.13
            self.next_blink = now + 2.2 + random.random() * 2.5
        if self.state == "speaking" and now > self.speaking_until:
            self.state = "happy" if random.random() < 0.5 else "idle"
        self._wander(now)
        self._draw()
        self.root.after(50, self._tick)

    def _wander(self, now):
        if not self.wandering or self.drag:
            return
        x = self.root.winfo_x()
        y = self.root.winfo_y()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        if self.target is None:
            if now < self.pause_until:
                return
            # new random destination, biased to the lower half of the
            # screen (clamped so small screens never get an empty range)
            x_hi = max(21, sw - W - 20)
            y_hi = max(21, sh - H - 20)
            y_lo = max(20, min(sh // 2, y_hi - 1))
            self.target = (random.randint(20, x_hi),
                           random.randint(y_lo, y_hi))
            return
        tx, ty = self.target
        dx, dy = tx - x, ty - y
        dist = math.hypot(dx, dy)
        if dist < 6:
            self.target = None
            self.pause_until = now + random.uniform(3, 9)
            self.state = "idle"
            return
        step = 5
        nx = x + int(dx / dist * step)
        ny = y + int(dy / dist * step)
        self.root.geometry(f"+{nx}+{ny}")

    # ---------------- interaction ----------------
    def _on_click(self, event):
        self.drag = (event.x_root - self.root.winfo_x(),
                     event.y_root - self.root.winfo_y())
        self.pause_until = time.time() + 12  # don't wander right after a drag

    def _on_drag(self, event):
        if self.drag:
            self.root.geometry(f"+{event.x_root - self.drag[0]}+{event.y_root - self.drag[1]}")

    def _on_drop(self, event):
        if self.drag:
            moved = abs(event.x_root - self.root.winfo_x()) > 4
            self.drag = None
            if not moved:
                self.open_chat()

    def _on_right_click(self, event):
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def toggle_wander(self):
        self.wandering = not self.wandering
        if not self.wandering:
            self.target = None

    def open_browser(self):
        import webbrowser
        webbrowser.open(BASE + "/")

    def open_chat(self):
        if self.chat_win and self.chat_win.winfo_exists():
            self.chat_win.lift()
            return
        self.state = "listening"
        win = tk.Toplevel(self.root)
        self.chat_win = win
        win.title("Trò chuyện với MILO")
        win.attributes("-topmost", True)
        win.geometry("340x220")
        tk.Label(win, text="Nói gì với MILO nào?", font=("Segoe UI", 11, "bold")).pack(pady=(10, 4))
        reply = tk.Label(win, text="MILO đang nghe…", wraplength=300, justify="left",
                         font=("Segoe UI", 11))
        reply.pack(pady=6, padx=12, fill="x")
        entry = tk.Entry(win, font=("Segoe UI", 11))
        entry.pack(pady=6, padx=12, fill="x")
        entry.focus()

        def send(event=None):
            text = entry.get().strip()
            if not text:
                return
            entry.delete(0, "end")
            reply.config(text="MILO đang nghĩ…")
            self.state = "listening"
            threading.Thread(target=lambda: self._ask(text, reply), daemon=True).start()

        tk.Button(win, text="Gửi cho MILO", command=send).pack(pady=4)
        entry.bind("<Return>", send)
        win.protocol("WM_DELETE_WINDOW", lambda: (win.destroy(), setattr(self, "chat_win", None)))

    def _ask(self, text, reply_label):
        try:
            raw = post_json("/api/chat", {"message": text, "child": "child1",
                                          "activity": "chat"})
            answer = json.loads(raw.decode("utf-8")).get("text", "")
        except Exception as e:
            answer = f"MILO chưa nghe được (server chưa chạy?): {e}"
        self.root.after(0, lambda: reply_label.config(text=answer))
        self._speak(answer)

    def _speak(self, text):
        """Neural voice via the server (/api/tts MP3), played with the
        built-in Windows MediaPlayer through PowerShell. No extra libs."""
        if not text or not sys.platform.startswith("win"):
            return
        self.state = "speaking"
        try:
            mp3 = post_json("/api/tts", {"text": text[:800], "lang": ""}, timeout=45)
        except Exception:
            self.state = "idle"
            return
        path = os.path.join(tempfile.gettempdir(), "milo_pet_reply.mp3")
        with open(path, "wb") as f:
            f.write(mp3)
        self.speaking_until = time.time() + max(2.0, len(text) * 0.09)
        ps = (
            "Add-Type -AssemblyName PresentationCore; "
            f"$p = New-Object System.Windows.Media.MediaPlayer; "
            f"$p.Open('{path}'); $p.Play(); "
            f"Start-Sleep -Seconds {max(2, int(len(text) * 0.09))}"
        )
        try:
            self.speech_proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-Command", ps],
                creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


def main():
    if not server_alive():
        start_server()
        for _ in range(30):
            if server_alive():
                break
            time.sleep(0.5)
    root = tk.Tk()
    root.title("MILO")
    MiloPet(root)
    root.mainloop()


if __name__ == "__main__":
    main()
