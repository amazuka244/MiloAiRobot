"""MILO Brain - self-learning memory (the "não").

MILO learns from everyday conversation and stores what it learns in a
local SQLite database (data/milo_brain.db, on the family's own computer
only - nothing is uploaded anywhere by this module).

What MILO learns, transparently and deterministically:
- Facts a child states: name, age, likes, dislikes, family/pets, school.
- Conversation history per child (Bé 1 / Bé 2 kept strictly separate).
- A personality profile per child, built from the data: how talkative
  they are, how curious (question ratio), favourite topics, how much
  English they use, and the hours they usually talk to MILO.

Parents stay in control: the whole memory of a child can be read via
GET /api/memory/<child> and wiped via DELETE /api/memory/<child>.
Raw audio is never stored - only the text of conversations.
"""
import re
import sqlite3
import time
from pathlib import Path

import os
import sys

# Where the brain lives. Default: the project's data/ folder - or, when
# running as MILO.exe, a MILO_Data folder next to the exe (writable and
# easy to back up). Parents can move it anywhere (another drive, a
# synced folder, a USB backup) by setting MILO_DATA_DIR - MILO works
# fully offline either way.
if os.environ.get("MILO_DATA_DIR"):
    _DATA_DIR = Path(os.environ["MILO_DATA_DIR"])
elif getattr(sys, "frozen", False):
    _DATA_DIR = Path(sys.executable).resolve().parent / "MILO_Data"
else:
    _DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = _DATA_DIR / "milo_brain.db"

TOPIC_KEYWORDS = {
    "football": ["football", "soccer", "đá bóng", "bóng đá"],
    "animals": ["dog", "cat", "bird", "fish", "chó", "mèo", "chim", "cá", "animal", "động vật"],
    "school": ["school", "teacher", "class", "trường", "lớp", "cô giáo", "bài tập", "homework"],
    "food": ["eat", "food", "rice", "hungry", "ăn", "cơm", "đói", "bánh", "milk", "sữa"],
    "space": ["space", "moon", "star", "planet", "vũ trụ", "mặt trăng", "ngôi sao", "astronaut"],
    "music": ["music", "sing", "song", "nhạc", "hát", "bài hát"],
    "drawing": ["draw", "paint", "vẽ", "tranh", "color", "màu"],
    "games": ["game", "play", "trò chơi", "chơi game", "lego", "puzzle"],
    "stories": ["story", "stories", "truyện", "kể chuyện"],
    "family": ["mother", "father", "mom", "dad", "brother", "sister", "mẹ", "bố", "anh", "em", "family", "gia đình"],
}

_VI_DIACRITICS = re.compile(
    r"[àáâãèéêìíòóôõùúăđĩũơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)


def _db(path=None):
    p = Path(path) if path else DB_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p))
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS children (
        child_id TEXT PRIMARY KEY, name TEXT, age INTEGER, updated_at REAL);
    CREATE TABLE IF NOT EXISTS facts (
        child_id TEXT, kind TEXT, value TEXT, confidence REAL,
        updated_at REAL, PRIMARY KEY (child_id, kind, value));
    CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT, child_id TEXT, role TEXT,
        text TEXT, ts REAL);
    CREATE TABLE IF NOT EXISTS topic_counts (
        child_id TEXT, topic TEXT, count INTEGER DEFAULT 0,
        PRIMARY KEY (child_id, topic));
    CREATE TABLE IF NOT EXISTS stats (
        child_id TEXT PRIMARY KEY, messages INTEGER DEFAULT 0,
        questions INTEGER DEFAULT 0, words INTEGER DEFAULT 0,
        english_messages INTEGER DEFAULT 0, first_seen REAL, last_seen REAL);
    CREATE TABLE IF NOT EXISTS active_hours (
        child_id TEXT, hour INTEGER, count INTEGER DEFAULT 0,
        PRIMARY KEY (child_id, hour));
    """)
    return conn


def _upsert_fact(conn, child, kind, value, confidence=0.9):
    value = value.strip().strip(".,! ")
    if not value or len(value) > 60:
        return
    conn.execute(
        "INSERT INTO facts (child_id, kind, value, confidence, updated_at) "
        "VALUES (?,?,?,?,?) ON CONFLICT(child_id, kind, value) DO UPDATE SET "
        "confidence=excluded.confidence, updated_at=excluded.updated_at",
        (child, kind, value, confidence, time.time()))


def extract_facts(text):
    """Pull stated facts out of one child message. Returns list of (kind, value)."""
    low = text.lower()
    out = []
    m = re.search(r"(?:my name is|tên con là|con tên là|i am called)\s+([A-Za-zÀ-ỹ]+)", text, re.I)
    if m:
        out.append(("name", m.group(1).capitalize()))
    m = re.search(r"(?:i am|con|i'm)\s+(\d{1,2})\s*(?:years old|tuổi)", low)
    if m:
        out.append(("age", m.group(1)))
    for pat, kind in ((r"(?:i like|i love|con thích|em thích)\s+([^.,!;]+)", "likes"),
                      (r"(?:i don't like|i do not like|con không thích|em không thích)\s+([^.,!;]+)", "dislikes")):
        m = re.search(pat, low)
        if m:
            out.append((kind, m.group(1)))
    m = re.search(r"(?:my|con có một con|i have a)\s+(dog|cat|bird|fish|chó|mèo|chim|cá)\b", low)
    if m:
        out.append(("pet", m.group(1)))
    return out


def learn(child, role, text, path=None):
    """Store one conversation turn and learn from it if it is the child's."""
    conn = _db(path)
    try:
        now = time.time()
        conn.execute("INSERT INTO conversations (child_id, role, text, ts) VALUES (?,?,?,?)",
                     (child, role, text, now))
        if role == "user":
            for kind, value in extract_facts(text):
                if kind == "name":
                    conn.execute("INSERT INTO children (child_id, name, updated_at) VALUES (?,?,?) "
                                 "ON CONFLICT(child_id) DO UPDATE SET name=excluded.name, updated_at=excluded.updated_at",
                                 (child, value, now))
                elif kind == "age":
                    conn.execute("INSERT INTO children (child_id, age, updated_at) VALUES (?,?,?) "
                                 "ON CONFLICT(child_id) DO UPDATE SET age=excluded.age, updated_at=excluded.updated_at",
                                 (child, int(value), now))
                else:
                    _upsert_fact(conn, child, kind, value)
            low = text.lower()
            for topic, words in TOPIC_KEYWORDS.items():
                if any(w in low for w in words):
                    conn.execute("INSERT INTO topic_counts (child_id, topic, count) VALUES (?,?,1) "
                                 "ON CONFLICT(child_id, topic) DO UPDATE SET count=count+1",
                                 (child, topic))
            is_question = ("?" in text) or any(w in low for w in ("tại sao", "vì sao", "why", "what", "how", "là gì"))
            is_english = not _VI_DIACRITICS.search(text) and len(re.findall(r"[a-z]{2,}", low)) >= 2
            hour = time.localtime(now).tm_hour
            conn.execute("INSERT INTO active_hours (child_id, hour, count) VALUES (?,?,1) "
                         "ON CONFLICT(child_id, hour) DO UPDATE SET count=count+1", (child, hour))
            conn.execute(
                "INSERT INTO stats (child_id, messages, questions, words, english_messages, first_seen, last_seen) "
                "VALUES (?,?,?, ?,?,?,?) ON CONFLICT(child_id) DO UPDATE SET "
                "messages=messages+1, questions=questions+?, words=words+?, "
                "english_messages=english_messages+?, last_seen=?",
                (child, 1, 1 if is_question else 0, len(text.split()),
                 1 if is_english else 0, now, now,
                 1 if is_question else 0, len(text.split()),
                 1 if is_english else 0, now))
        conn.commit()
    finally:
        conn.close()


def profile(child, path=None):
    """The full learned picture of one child: identity, facts, personality."""
    conn = _db(path)
    try:
        row = conn.execute("SELECT name, age FROM children WHERE child_id=?", (child,)).fetchone()
        facts = {}
        for kind, value in conn.execute("SELECT kind, value FROM facts WHERE child_id=? ORDER BY updated_at", (child,)):
            facts.setdefault(kind, []).append(value)
        topics = conn.execute("SELECT topic, count FROM topic_counts WHERE child_id=? ORDER BY count DESC", (child,)).fetchall()
        st = conn.execute("SELECT messages, questions, words, english_messages FROM stats WHERE child_id=?", (child,)).fetchone()
        hours = conn.execute("SELECT hour, count FROM active_hours WHERE child_id=? ORDER BY count DESC LIMIT 3", (child,)).fetchall()
        personality = {}
        if st and st[0]:
            msgs, qs, words, eng = st
            personality = {
                "talkative": round(min(1.0, (words / max(msgs, 1)) / 12.0), 2),
                "curious": round(qs / msgs, 2),
                "english_ratio": round(eng / msgs, 2),
                "messages_total": msgs,
                "favourite_topics": [t for t, _ in topics[:3]],
                "usual_hours": [h for h, _ in hours],
            }
        return {
            "child": child,
            "name": row[0] if row else None,
            "age": row[1] if row else None,
            "facts": facts,
            "topics": {t: c for t, c in topics},
            "personality": personality,
        }
    finally:
        conn.close()


def memory_note(child, path=None):
    """A short text injected into MILO's system prompt so replies USE the memory."""
    p = profile(child, path)
    bits = []
    if p["name"]:
        bits.append(f"The child's name is {p['name']}" + (f", age {p['age']}" if p["age"] else "") + ".")
    for kind in ("likes", "dislikes", "pet"):
        for v in p["facts"].get(kind, []):
            bits.append(f"{kind}: {v}.")
    if p["personality"].get("favourite_topics"):
        bits.append("Favourite topics so far: " + ", ".join(p["personality"]["favourite_topics"]) + ".")
    if not bits:
        return ""
    return ("What you (MILO) remember about this child from your past "
            "conversations - use it naturally, like a friend who remembers: "
            + " ".join(bits))


def wipe(child, path=None):
    conn = _db(path)
    try:
        for table in ("children", "facts", "conversations", "topic_counts", "stats", "active_hours"):
            conn.execute(f"DELETE FROM {table} WHERE child_id=?", (child,))
        conn.commit()
    finally:
        conn.close()
