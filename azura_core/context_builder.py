from azura_core.memory_manager import (
    get_user_memory,
    get_history
)

from azura_core.emotion import detect_emotion

OWNER_NAME = "Aman"

# =========================
# DETECT USER STYLE
# =========================
def detect_style(text):

    text = text.lower()

    hinglish_words = [
        "kya", "kaise", "tum", "hai",
        "kar", "nahi", "kyu", "acha",
        "hii", "kr", "rha", "raha",
        "hu", "ho", "bolo", "sunao",
        "samjha", "matlab", "bhai"
    ]

    count = 0

    for w in hinglish_words:
        if w in text:
            count += 1

    if count >= 2:
        return "hinglish"

    return "english"

# =========================
# BUILD CONTEXT
# =========================
def build_context(user_id, username, message):

    memory = get_user_memory(user_id)

    history = get_history(user_id)

    emotion = detect_emotion(message)

    style = detect_style(message)

    history_text = ""

    for h in history[-8:]:

        history_text += f"{h['role']}: {h['text']}\n"

    context = f"""
Owner Name:
{OWNER_NAME}

Current User:
- Name: {username}
- Mood: {memory.get("mood")}
- Relationship Level: {memory.get("relationship")}
- Topics: {memory.get("topics")}

Detected Emotion:
{emotion}

Detected User Style:
{style}

Recent Conversation:
{history_text}

Current Message:
{message}

IMPORTANT INSTRUCTIONS:

- Mirror the user's language naturally
- If user speaks Hinglish, reply in Hinglish
- Match the user's vibe and texting style
- Speak casually like a real Telegram user
- Avoid robotic or formal replies
- Keep continuity from previous chats
- Be emotionally aware
- Keep replies human-like
- Use emojis naturally sometimes
- Avoid essay-style replies unless needed
"""

    return context
