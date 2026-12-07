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


# --- Context-based questions (v1.3.14, Richard 2026-12-07) ---------------
# "Xây dựng câu hỏi dựa vào ngữ cảnh đi": MILO no longer asks the same
# canned question for a topic. Every follow-up is BUILT from the real
# context of this moment, in priority order:
#   1. what the camera sees right now (visual: book, ball, teddy, ...),
#   2. what the child JUST said (topic + where/when/with-whom detail),
#   3. what they talked about earlier (history - keep the thread, and
#      never ask the same question twice in one visit),
#   4. what MILO remembers about this child (likes / favourite topics),
#   5. the time of day (morning / afternoon / evening).
# Still fully offline and deterministic: templates + extracted slots,
# no LLM. The same context is also passed to the real-AI providers by
# server.py so they ask contextually too.
import datetime as _dt

_VISUAL_QUESTIONS = {
    # key -> templates; {label} is the object the camera actually saw.
    "with_book": ["MILO thấy bạn có {label} kìa! Bạn đang đọc truyện gì vậy? What book is that?",
                  "Quyển {label} đó kể về gì vậy? Bạn thích đoạn nào nhất?"],
    "with_ball": ["Có {label} kìa! Bạn vừa chơi xong hả? Did you win?",
                  "Bạn đá {label} với ai vậy? Đội bạn thắng không?"],
    "with_teddy": ["Bạn có {label} kìa! Gấu của bạn tên gì vậy?",
                   "{label} của bạn có thích nghe chuyện không? Kể MILO nghe về gấu của bạn đi!"],
    "with_dog": ["Có một bạn {label} ở đó kìa! Chó của bạn tên gì?",
                 "Bạn {label} đang làm gì vậy? Nó có ngoan không?"],
    "with_cat": ["MILO thấy một bạn {label}! Mèo đang làm gì vậy?",
                 "Bạn {label} tên gì? Nó thích chơi gì nhất?"],
    "with_backpack": ["Bạn mang {label} kìa — bạn mới đi học về hay sắp đi đâu vậy?",
                      "Trong {label} của bạn có gì vui không? Kể MILO nghe đi!"],
    "with_snack": ["Bạn đang ăn {label} hả? Ngon không?",
                   "{label} đó ai cho bạn vậy? Bạn thích ăn gì nhất?"],
    "with_cup": ["Bạn đang uống gì vậy? Is it yummy?",
                 "Cốc đó của ai vậy? Bạn uống có ngon không?"],
    "with_bottle": ["Bạn đang uống nước hả? Uống nước tốt lắm! Bạn khát lắm à?"],
    "with_phone": ["MILO thấy có điện thoại kìa. Bạn đang xem gì vậy?"],
    "moving_a_lot": ["Whoa, bạn đang chơi gì mà nhúc nhích hoài vậy? Are you dancing?",
                     "Bạn đang làm gì mà vui vậy? MILO thấy bạn cử động liên tục nè!"],
    "dancing": ["Bạn đang nhảy theo nhạc gì vậy? MILO nhảy cùng được không?",
                "Điệu nhảy đó bạn học ở đâu vậy? Dạy MILO với!"],
    "arms_up": ["Bạn giơ tay cao quá! Bạn muốn với lấy gì vậy?",
                "Giơ tay lên là bạn đang muốn nói gì với MILO hả?"],
    "sitting_still": ["Bạn ngồi yên nãy giờ nè... Bạn đang làm bài tập hay đang đọc gì vậy?",
                      "MILO thấy bạn ngồi tập trung lắm. Bạn đang làm gì vậy, kể MILO nghe với?"],
    "looking_away": ["Bạn đang nhìn gì ở đằng kia vậy? What are you looking at?",
                     "Ơ, có gì hay ở phía đó hả? Kể MILO nghe với!"],
    "two_friends": ["Hai bạn đang làm gì cùng nhau vậy? Chơi với MILO luôn không?",
                    "Hai bạn chơi trò gì vậy? MILO chơi cùng được không?"],
    "very_close": ["Ui, bạn lại gần MILO quá nè! Bạn muốn nói gì với MILO hả?"],
    "far_away": ["MILO thấy bạn ở xa xa kìa! Lại gần đây với MILO một chút được không?"],
}

# Nouns a child actually mentions, with a friendly Vietnamese label.
# Used to name the TOPIC of the follow-up question.
_TOPIC_NOUNS = [
    (("football", "soccer", "đá bóng", "bóng đá"), "đá bóng", "football"),
    (("school", "trường", "lớp học", "teacher", "cô giáo", "bài tập", "homework"), "trường học", "school"),
    (("dog", "chó"), "chú chó", "dog"),
    (("cat", "mèo"), "bạn mèo", "cat"),
    (("book", "sách", "truyện"), "quyển sách", "book"),
    (("ball", "bóng"), "quả bóng", "ball"),
    (("game", "trò chơi", "chơi game", "lego"), "trò chơi", "game"),
    (("food", "ăn", "cơm", "bánh", "đói"), "món ăn", "food"),
    (("friend", "bạn"), "bạn bè", "friends"),
    (("rain", "mưa"), "trời mưa", "rain"),
    (("music", "nhạc", "hát", "bài hát"), "bài hát", "music"),
    (("draw", "vẽ", "tranh"), "bức vẽ", "drawing"),
    (("space", "vũ trụ", "mặt trăng", "ngôi sao"), "vũ trụ", "space"),
    (("happy", "vui"), "chuyện vui", "fun"),
    (("tired", "mệt", "buồn ngủ"), "chuyện mệt", "tired"),
]

# Detail slots pulled straight out of the child's own sentence.
_PLACE_PAT = re.compile(r"ở\s+(trường|nhà|công viên|lớp|nhà bà|nhà ông)\b")
_WITH_PAT = re.compile(r"(?:với|cùng)\s+([A-Za-zÀ-ỹ]+(?:\s+[A-Za-zÀ-ỹ]+){0,1})")
_WHEN_PAT = re.compile(r"\b(hôm nay|hôm qua|tối qua|sáng nay|chiều nay)\b")


def _time_slot(now=None):
    h = (now or _dt.datetime.now()).hour
    if 5 <= h < 11:
        return "morning", "buổi sáng"
    if 11 <= h < 13:
        return "midday", "buổi trưa"
    if 13 <= h < 17:
        return "afternoon", "buổi chiều"
    if 17 <= h < 19:
        return "evening", "buổi tối"
    if 19 <= h < 21:
        return "night", "tối nay"
    return "late", "khuya rồi"


def _detect_topic(low):
    for keywords, label_vi, label_en in _TOPIC_NOUNS:
        if any(k in low for k in keywords):
            return label_vi, label_en
    return None, None


def _extract_detail(low):
    out = {}
    m = _PLACE_PAT.search(low)
    if m:
        out["place"] = "ở " + m.group(1)
    m = _WITH_PAT.search(low)
    if m:
        out["with"] = "với " + m.group(1).strip()
    m = _WHEN_PAT.search(low)
    if m:
        out["when"] = m.group(1)
    return out


def _assistant_texts(history):
    return [t.get("content", "") for t in (history or [])
            if t.get("role") == "assistant"]


def _asked_recently(history, *needles):
    asked = " ".join(_assistant_texts(history)[-4:]).lower()
    return any(n.lower() in asked for n in needles if n)


def build_contextual_question(message, history=None, memory=None,
                              visual=None, now=None):
    """Build ONE follow-up question from the real context. Returns "" if
    no context is strong enough - the caller then falls back to its
    generic line. `visual` is {"key": "with_book", "label": "sách"} or a
    plain key string, as sent by the frontend camera context."""
    text = (message or "").strip()
    low = text.lower()
    history = history or []
    en = _looks_english(text)

    # 1) What the camera sees right now beats everything else: it is
    #    happening in front of MILO, not in a sentence.
    vkey = None
    vlabel = ""
    if isinstance(visual, dict):
        vkey, vlabel = visual.get("key"), visual.get("label") or ""
    elif isinstance(visual, str):
        vkey = visual
    if vkey in _VISUAL_QUESTIONS:
        lines = _VISUAL_QUESTIONS[vkey]
        pick = lines[len(_assistant_texts(history)) % len(lines)]
        default_label = {"with_book": "quyển sách", "with_ball": "quả bóng",
                         "with_teddy": "gấu bông", "with_dog": "chú chó",
                         "with_cat": "bạn mèo", "with_backpack": "ba lô",
                         "with_snack": "món đó", "with_cup": "cốc đó",
                         "with_bottle": "chai nước", "with_phone": "điện thoại"}.get(vkey, "đồ đó")
        q = pick.format(label=vlabel or default_label)
        if not _asked_recently(history, q[:18]):
            return q

    # 2) What the child just said: topic + its own where/when/with detail.
    topic_vi, topic_en = _detect_topic(low)
    if topic_vi:
        topic = topic_en if en else topic_vi
        d = _extract_detail(low)
        place = (" " + d["place"]) if d.get("place") else ""
        when = (" " + d["when"]) if d.get("when") else ""
        with_who = (" " + d["with"]) if d.get("with") else ""
        turn = len(_assistant_texts(history))
        # Mirror the child's language: English in -> English question.
        if en:
            variants = [
                f"Tell me more about {topic}{place}{when} — what was fun about it?",
                f"And then what? How was {topic}{with_who}?",
                f"What do you like most about {topic}?",
                f"If {topic} could talk, what would it say to you?",
                f"Why do you like {topic}? What do you think?",
            ]
        else:
            variants = [
                f"Kể MILO nghe thêm về {topic}{place}{when} đi — có gì vui không?",
                f"Rồi sao nữa? {topic}{with_who} thế nào, kể tiếp đi!",
                f"Bạn thích {topic} nhất ở điểm nào? What do you like most about it?",
                f"Nếu {topic} mà biết nói thì nó sẽ nói gì với bạn nhỉ?",
                f"Sao bạn lại thích {topic} vậy? Bạn nghĩ vì sao?",
            ]
        for i in range(len(variants)):
            q = variants[(turn + i) % len(variants)]
            if not _asked_recently(history, q[:18]):
                return q

    # 3) What MILO remembers: a like / favourite topic NOT mentioned just
    #    now - a friend brings up what they remember, unprompted.
    facts = (memory or {}).get("facts", {}) or {}
    likes = facts.get("likes", []) or []
    favs = ((memory or {}).get("personality", {}) or {}).get("favourite_topics", []) or []
    for like in list(likes) + [f for f in favs if f not in likes]:
        if like and like.lower() not in low:
            q = (f"Hôm trước bạn bảo thích {like} — hôm nay bạn có {like} không? "
                 f"Kể MILO nghe đi!")
            if not _asked_recently(history, like):
                return q
    for pet in facts.get("pet", []) or []:
        if pet and pet.lower() not in low:
            q = f"Con {pet} của bạn hôm nay có nghịch không? Nó có làm gì vui không?"
            if not _asked_recently(history, pet):
                return q

    # 4) Time of day - only for short messages / greetings, so MILO does
    #    not interrupt a real story with "what time is it" small talk.
    if len(text.split()) <= 4:
        slot, label_vi = _time_slot(now)
        time_q = {
            "morning": "Sáng nay bạn đã làm gì vui rồi? Kể MILO nghe đi!",
            "midday": "Trưa nay bạn ăn gì ngon vậy?",
            "afternoon": "Chiều nay bạn có đi chơi không? Bạn muốn làm gì nào?",
            "evening": "Tối nay bạn muốn MILO kể chuyện gì không?",
            "night": "Tối nay bạn muốn nói chuyện gì với MILO nào?",
            "late": "Khuya rồi, mai mình nói chuyện tiếp nhé? Bạn muốn nói gì trước khi ngủ?",
        }.get(slot)
        if time_q and not _asked_recently(history, time_q[:18]):
            return time_q
    return ""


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


def _with_question(reaction, message, history, memory, visual):
    """Keep the reaction, but swap its generic trailing question for one
    question BUILT from the context (v1.3.14). One question only, so the
    child is never asked two things at once."""
    q = build_contextual_question(message, history=history, memory=memory,
                                  visual=visual)
    if not q:
        return reaction
    # Drop the reaction's own question sentence(s) - the contextual one
    # replaces them; keep the exclamation / statement part.
    kept = [s.strip() for s in re.split(r"(?<=[.!?])\s+", reaction)
            if s.strip() and not s.strip().endswith("?")]
    base = " ".join(kept) if kept else reaction.split("?")[0].strip()
    return (base + " " + q).strip()


def reply(message, child="child1", activity="chat", history=None, memory=None,
          visual=None):
    """Return a MILO reply dict: {text, mood, mode?}. Conversation only.
    `memory` is the learned profile from milo_memory.profile() - MILO uses
    it like a friend who remembers: greet by name, recall stated facts.
    `visual` is the live camera context {"key": ..., "label": ...} - what
    MILO can see right now - so questions can be about the real scene."""
    text = (message or "").strip()
    low = text.lower()
    name = (memory or {}).get("name") or ("Bé 1" if child != "child2" else "Bé 2")

    if not text:
        q = build_contextual_question("", history=history, memory=memory,
                                      visual=visual)
        return {"text": f"Hi {name}! MILO is here. " + (q or "What do you want to talk about today?"),
                "mood": "listening"}

    if any(w in low for w in ("hello", "hi milo", "xin chào", "chào milo")):
        q = build_contextual_question(text, history=history, memory=memory,
                                      visual=visual)
        return {"text": f"Hello {name}! " + (q or "How are you today? Tell me something fun!"),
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

    # Everyday topics: react like a person, then ask a question BUILT from
    # this turn's context (v1.3.14) instead of the old fixed question.
    for keywords, reaction in TOPIC_REACTIONS:
        if any(k in low for k in keywords):
            fix = _recast(low)
            base = ((fix.strip() + " ") if fix.strip() else "") + reaction
            return {"text": _with_question(base, text, history, memory, visual),
                    "mood": "speaking", "mode": "chat"}

    fix = _recast(low)
    if fix:
        q = build_contextual_question(text, history=history, memory=memory,
                                      visual=visual)
        return {"text": fix.strip() + " " + (q or "And then what happened? Tell me more!"),
                "mood": "speaking", "mode": "chat"}

    if _looks_english(text):
        q = build_contextual_question(text, history=history, memory=memory,
                                      visual=visual)
        return {"text": f"Oh really? “{text}” — " + (q or "tell me more about that! What happened next?"),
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
    q = build_contextual_question(text, history=history, memory=memory,
                                  visual=visual)
    return {"text": "Thật à? Hay quá! " + (q or "Bạn kể tiếp cho MILO nghe đi — "
                    "MILO muốn nghe hết câu chuyện của bạn!"),
            "mood": "speaking", "mode": "chat"}
