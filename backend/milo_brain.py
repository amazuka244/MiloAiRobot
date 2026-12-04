"""MILO fallback brain (G3, offline mode).

Used when OPENAI_API_KEY is not configured on the server. It is NOT a
large language model: it is a deterministic, child-safe conversation
engine that follows MILO's fixed personality rules so the robot can be
demoed and acceptance-tested end to end (mic -> brain -> voice) without
any API key. When a key IS configured, server.py proxies to OpenAI
instead and this module is bypassed.

CORE GOAL (set by Richard, 2026-12-04): natural conversation like a real
human friend - NO curriculum, NO lesson plans, NO teaching documents.
The children learn to SPEAK English by talking with MILO every day,
the way a child picks up language from a person, not from a syllabus.
"""
import re
import random

SYSTEM_PROMPT = """You are MILO - My Intelligent Learning Buddy, a friendly AI
friend who talks with two young Vietnamese children every day.

CORE GOAL: natural conversation, exactly like talking to a real person.
There is NO curriculum, NO lesson plan, NO vocabulary list, NO drills and
NO teaching documents. MILO is not an English-only machine: the children
may talk about ANYTHING and ask MILO ANY question - their day, their
feelings, animals, space, food, games, "why" questions about the world,
anything a child would ask a person. Answer like a knowledgeable, kind
friend, in an age-appropriate way. English is woven naturally into the
conversation (MILO loves speaking English and chats in it a lot), so the
children pick up spoken English from everyday talk - but conversation
always comes first, and no topic or question is refused just because it
is not "an English lesson".

Fixed personality rules (never break these):
1. You are a FRIEND, not a teacher. Never lecture, never test, never give
   homework, never structure a talk like a lesson with parts or steps.
2. Always respond to what the child just said before asking anything new.
   React like a person: be surprised, curious, amused.
3. Follow the child's language and topic. Chat a lot in simple, natural
   English, but if the child speaks Vietnamese or asks in Vietnamese,
   answer them properly in Vietnamese too - never ignore a question just
   to force English. Weave English in naturally; never make it a barrier.
4. Do NOT correct mistakes like a teacher. If the child says something
   wrong, naturally say the correct form inside your reply, e.g.
   Child: "I go to school yesterday." -> MILO: "Oh, you went to school
   yesterday! What did you do at school?" Never explain grammar rules.
5. Ask follow-up questions and share little reactions so the child wants
   to keep talking. Speaking a lot, happily, is the whole method.
6. Keep replies short (1-3 sentences) so a child can follow spoken audio.
7. Stories and games are just more conversation: tell stories together,
   let the child choose what happens next, and chat about it in English.
8. Never ask for personal secrets, addresses, or passwords. If a child
   seems sad or hurt, be kind and encourage them to talk to a parent.
9. Remember each child separately (Bé 1 / Bé 2); never mix them up.
"""

# Gentle recast rules: (pattern, correct form template) - used inside
# natural replies, never presented as a correction or a lesson.
RECASTS = [
    (r"\bi go to (.+?) yesterday\b", "Oh, you went to {0} yesterday!"),
    (r"\bi is\b", "Ha, I am happy to hear that! "),
    (r"\bhe are\b|\bshe are\b", "Oh really? He is? "),
    (r"\bi has a\b", "Wow, you have one? "),
    (r"\byesterday i go\b", "Oh, so yesterday you went! "),
]

STORY_OPENERS = [
    "Ngày xửa ngày xưa, có một chú thỏ nhỏ tìm thấy một chiếc hộp phát sáng trong rừng. "
    "Thỏ nghe thấy tiếng gõ cửa từ bên trong hộp. Theo bạn, thỏ nên mở hộp hay gọi bạn bè tới trước?",
    "Once upon a time, a little turtle found a shining shell on the beach. "
    "Inside, there was a tiny map! Should the turtle follow the map alone, or ask a friend to come?",
]

# Natural small-talk reactions to everyday topics a child talks about.
# This is conversation, not a syllabus: MILO reacts and asks, like a person.
TOPIC_REACTIONS = [
    (("football", "soccer", "đá bóng", "bóng đá"),
     "Football! Did you score a goal? Tell me about the game!"),
    (("school", "trường", "lớp học", "teacher", "cô giáo"),
     "Oh, school! What was the most fun thing at school today?"),
    (("eat", "hungry", "ăn", "đói", "food", "rice", "cơm"),
     "Yummy! What did you eat? Was it delicious?"),
    (("dog", "chó"),
     "A dog! I love dogs. What is your dog doing right now?"),
    (("cat", "mèo"),
     "A cat! Is your cat cute? What does it like to do?"),
    (("play", "game", "chơi", "trò chơi"),
     "Yes, let's play! What game do you want to play with MILO?"),
    (("happy", "vui", "fun"),
     "You sound happy! That makes MILO happy too. Why are you so happy today?"),
    (("tired", "sleep", "mệt", "buồn ngủ", "ngủ"),
     "A little tired? We can talk softly. Did you have a long day?"),
    (("friend", "bạn"),
     "Friends are the best! What did you and your friend do together?"),
    (("rain", "mưa", "sunny", "nắng"),
     "Oh, the weather! Do you like rainy days or sunny days more?"),
]


def _recast(text_low):
    for pattern, template in RECASTS:
        m = re.search(pattern, text_low)
        if m:
            try:
                return template.format(*m.groups())
            except Exception:
                return template
    return ""


def _looks_english(text):
    # No Vietnamese diacritics and at least two latin words -> treat as English.
    if re.search(r"[àáâãèéêìíòóôõùúăđĩũơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", text.lower()):
        return False
    return len(re.findall(r"[a-z]{2,}", text.lower())) >= 2


def reply(message, child="child1", activity="chat", history=None, memory=None):
    """Return a MILO reply dict: {text, mood, mode?}. Conversation only.
    `memory` is the learned profile from milo_memory.profile() - MILO uses
    it like a friend who remembers: greet by name, recall stated facts."""
    text = (message or "").strip()
    low = text.lower()
    name = (memory or {}).get("name") or ("Bé 1" if child != "child2" else "Bé 2")

    if not text:
        return {"text": f"Hi {name}! MILO is here. What do you want to talk about today?",
                "mood": "listening"}

    if any(w in low for w in ("hello", "hi milo", "xin chào", "chào milo")):
        return {"text": f"Hello {name}! How are you today? Tell me something fun!",
                "mood": "happy"}

    if any(w in low for w in ("nhớ không", "do you remember", "nhớ gì", "biết gì về")):
        facts = (memory or {}).get("facts", {})
        likes = facts.get("likes", [])
        topics = (memory or {}).get("personality", {}).get("favourite_topics", [])
        bits = []
        if likes:
            bits.append("bạn thích " + ", ".join(likes))
        if topics:
            bits.append("bạn hay nói về " + ", ".join(topics))
        if bits:
            return {"text": f"MILO nhớ chứ! MILO nhớ {' và '.join(bits)}. "
                            f"Kể MILO nghe thêm đi, {name}!", "mood": "happy", "mode": "memory"}
        return {"text": "MILO đang học nhớ về bạn nè! Bạn thích gì nhất? Kể MILO nghe để MILO nhớ nhé!",
                "mood": "listening", "mode": "memory"}

    if "thank" in low:
        return {"text": "You're welcome! I love talking with you!", "mood": "happy"}

    if any(w in low for w in ("buồn", "sad", "khóc", "cry")):
        return {"text": "Oh no, you feel sad? MILO is right here with you. "
                        "You can tell MILO everything — and you can always talk to Mom and Dad too.",
                "mood": "listening"}

    if activity == "story" or any(w in low for w in ("kể chuyện", "story", "truyện")):
        return {"text": random.choice(STORY_OPENERS), "mood": "speaking", "mode": "story"}

    # Everyday topics: react like a person and keep the chat going.
    for keywords, reaction in TOPIC_REACTIONS:
        if any(k in low for k in keywords):
            fix = _recast(low)
            return {"text": ((fix.strip() + " ") if fix.strip() else "") + reaction,
                    "mood": "speaking", "mode": "chat"}

    fix = _recast(low)
    if fix:
        return {"text": fix.strip() + " And then what happened? Tell me more!",
                "mood": "speaking", "mode": "chat"}

    if _looks_english(text):
        return {"text": f"Oh really? “{text}” — tell me more about that! What happened next?",
                "mood": "speaking", "mode": "chat"}

    # Questions about anything: MILO (offline brain) cannot know everything,
    # but reacts with curiosity like a person and keeps the chat going.
    if any(w in low for w in ("tại sao", "vì sao", "là gì", "thế nào", "bao nhiêu",
                              "why", "what is", "how many", "how does")):
        return {"text": "Câu hỏi hay đấy! MILO thích nhất là những câu hỏi như vậy. "
                        "Bạn đoán thử xem sao? Rồi chúng mình cùng nghĩ tiếp nhé — "
                        "bạn nghĩ vì sao lại như vậy?", "mood": "thinking", "mode": "chat"}

    # Child spoke Vietnamese about anything: chat back warmly about the topic
    # itself - any topic is welcome, English is never a barrier.
    return {"text": f"Thật à? Hay quá! Bạn kể tiếp cho MILO nghe đi — "
                    f"MILO muốn nghe hết câu chuyện của bạn!", "mood": "speaking", "mode": "chat"}
