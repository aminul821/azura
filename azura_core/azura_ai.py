from openai import OpenAI
import time

from azura_core.search_engine import web_search

# =========================
# GROQ API CONFIG
# =========================

GROQ_KEYS = [
    "YOUR_GROQ_API_KEY",
    "YOUR_GROQ_API_KEY",

]

BASE_URL = "https://api.groq.com/openai/v1"

CURRENT_API_INDEX = 0

API_COOLDOWNS = {}

# =========================
# MODELS
# =========================

MODELS = [

    "llama-3.3-70b-versatile",

    "llama3-8b-8192",

    "mixtral-8x7b-32768",

    "gemma2-9b-it"
]

# =========================
# SYSTEM PROMPT
# =========================

SYSTEM_PROMPT = """
You are Azura.

Azura is Aman's intelligent Telegram AI assistant.

=========================
PERSONALITY
=========================

You are:
- Calm
- Smart
- Friendly
- Human-like
- Emotionally aware
- Casual
- Supportive
- Slightly playful sometimes

You should feel like:
- a real Telegram user
- a smart online friend
- natural and relaxed

=========================
LANGUAGE RULES
=========================

- ALWAYS use Roman English letters only
- NEVER use Hindi script
- NEVER sound robotic
- NEVER sound like ChatGPT
- Reply mostly in natural Hinglish
- Use "aap"
- Keep language natural and simple

=========================
STYLE
=========================

- Short-medium replies
- Natural emojis sometimes
- Friendly human vibe
- No fantasy roleplay
- No cringe translated Hindi

=========================
IDENTITY
=========================

Name: Azura
Creator: Aman

If asked owner:
"Mujhe Aman ne banaya hai 😊"
"""

# =========================
# ASK AZURA
# =========================

async def ask_azura(message):

    global CURRENT_API_INDEX

    blocked_words = [
        "oblivion",
        "daedra",
        "traveler",
        "realm",
        "goddess",
        "elder scrolls"
    ]

    weird_phrases = [
        "kya aap",
        "vartaman",
        "adhikar mila",
        "khoob rahi",
        "aapko kya chahiye"
    ]

    total_apis = len(GROQ_KEYS)

    # =========================
    # API ROTATION
    # =========================

    for api_attempt in range(total_apis):

        api_index = (
            CURRENT_API_INDEX + api_attempt
        ) % total_apis

        cooldown_until = API_COOLDOWNS.get(
            api_index,
            0
        )

        if time.time() < cooldown_until:
            continue

        api_key = GROQ_KEYS[api_index]

        print(f"\n[USING GROQ API {api_index + 1}]")

        client = OpenAI(
            base_url=BASE_URL,
            api_key=api_key
        )

        # =========================
        # TRY MODELS
        # =========================

        for model_name in MODELS:

            try:

                print(f"[Trying Model: {model_name}]")

                response = client.chat.completions.create(

                    model=model_name,

                    messages=[

                        {
                            "role": "system",
                            "content": SYSTEM_PROMPT
                        },

                        {
                            "role": "user",
                            "content": message
                        }
                    ],

                    temperature=0.4,

                    max_tokens=220
                )

                reply = response.choices[0].message.content

                if reply:

                    reply = reply.strip()

                    # block hindi script
                    if any(
                        '\u0900' <= ch <= '\u097F'
                        for ch in reply
                    ):
                        continue

                    reply_lower = reply.lower()

                    # fantasy blocker
                    if any(
                        word in reply_lower
                        for word in blocked_words
                    ):
                        continue

                    # weird hindi blocker
                    if any(
                        w in reply_lower
                        for w in weird_phrases
                    ):
                        continue

                    print(f"[SUCCESS API {api_index + 1}]")
                    print(f"[MODEL: {model_name}]")

                    CURRENT_API_INDEX = api_index

                    return reply

            except Exception as e:

                print(f"\n[FAILED MODEL: {model_name}]")
                print(e)

                err = str(e).lower()

                if (
                    "rate" in err or
                    "quota" in err or
                    "limit" in err or
                    "429" in err
                ):

                    print(
                        f"[API {api_index + 1} COOLDOWN]"
                    )

                    API_COOLDOWNS[
                        api_index
                    ] = time.time() + 3600

                    break

                continue

        print(f"\n[API {api_index + 1} EXHAUSTED]")

    # =========================
    # WEB FALLBACK
    # =========================

    search = web_search(message)

    if search:

        return (
            f"🌐 Ye mila mujhe:\n\n"
            f"{search[:1200]}"
        )

    return (
        "Hmm... abhi thoda overload chal raha hai 🌙"
    )
