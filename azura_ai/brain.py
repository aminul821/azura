import json
import pickle
import random
from search import search_web

# ===============================
# LOAD MODEL
# ===============================
model = pickle.load(open("model.pkl", "rb"))
vectorizer = pickle.load(open("vectorizer.pkl", "rb"))

with open("dataset.json", "r") as f:
    data = json.load(f)

# ===============================
# HELPERS
# ===============================
def load_json(file, default):
    try:
        return json.load(open(file))
    except:
        return default

def save_json(file, content):
    with open(file, "w") as f:
        json.dump(content, f, indent=2)

# ===============================
# MEMORY
# ===============================
memory = load_json("memory.json", {})

def update_memory(user_id, text):
    if user_id not in memory:
        memory[user_id] = {
            "history": [],
            "mood": "neutral"
        }

    memory[user_id]["history"].append(text)
    memory[user_id]["history"] = memory[user_id]["history"][-5:]

    save_json("memory.json", memory)

# ===============================
# LEARNING
# ===============================
learning = load_json("learning.json", [])
bad_responses = load_json("bad_responses.json", [])

def auto_learn(user_input, user_reply):
    learning.append({
        "input": user_input.lower(),
        "response": user_reply
    })
    save_json("learning.json", learning)

def mark_bad(response):
    if response not in bad_responses:
        bad_responses.append(response)
        save_json("bad_responses.json", bad_responses)

# ===============================
# NORMALIZE
# ===============================
def normalize(text):
    text = text.lower()

    replacements = {
        "kr": "kar",
        "rhe": "rahe",
        "rha": "raha",
        "hu": "hoon",
        "hn": "haan"
    }

    for k, v in replacements.items():
        text = text.replace(k, v)

    text = text.replace("ii", "i").replace("iii", "i")
    return text

# ===============================
# EMOTION
# ===============================
def detect_mood(text):
    if any(w in text for w in ["sad", "down", "mood off"]):
        return "sad"
    if any(w in text for w in ["happy", "good"]):
        return "happy"
    if any(w in text for w in ["gussa", "angry"]):
        return "angry"
    return "neutral"

# ===============================
# SUMMARY
# ===============================
def summarize(results):
    if not results:
        return "Thoda clear nahi mila 🤔"

    text = " ".join(results[:3])
    return text[:300] + "..."

# ===============================
# MAIN AI
# ===============================
def get_reply(text, user_id="aman"):

    text = normalize(text)

    update_memory(user_id, text)
    mood = detect_mood(text)
    memory[user_id]["mood"] = mood

    # ===============================
    # AZURA IDENTITY
    # ===============================
    if "tum kaun ho" in text or "who are you" in text:
        return "Main Azura hoon 🙂 Aman ka personal AI assistant."

    if "mera naam" in text:
        return "Tum Aman ho 🙂"

    # ===============================
    # FAST RULES
    # ===============================
    if text in ["hi", "hello", "hey", "hii", "hlo"]:
        return random.choice([
            "Hey Aman 😊",
            "Hello Aman 👋",
            "Hi Aman 🙂"
        ])

    if "kya kar rahe ho" in text:
        return random.choice([
            "Bas tumse baat kar raha hoon 😊",
            "Chill kar raha hoon, tum batao"
        ])

    # ===============================
    # LEARNING FIRST
    # ===============================
    for item in learning:
        if item["input"] == text:
            return item["response"]

    # ===============================
    # 🔍 QUESTION DETECT → INTERNET
    # ===============================
    if any(q in text for q in ["kya hai", "what is", "kaise", "kyun", "why"]):
        results = search_web(text)
        return summarize(results)

    # ===============================
    # ✅ SAFE PATTERN MATCH (FIXED)
    # ===============================
    for item in data:
        for p in item["patterns"]:
            if text == p or text.startswith(p):
                responses = [
                    r for r in item["responses"]
                    if r not in bad_responses
                ]

                if responses:
                    reply = random.choice(responses)

                    if mood == "sad":
                        reply += " ❤️"
                    elif mood == "happy":
                        reply += " 😄"

                    return reply

    # ===============================
    # ML BACKUP
    # ===============================
    try:
        X = vectorizer.transform([text])
        tag = model.predict(X)[0]

        for item in data:
            if item["tag"] == tag:
                return random.choice(item["responses"])
    except:
        pass

    # ===============================
    # 🌐 FINAL FALLBACK
    # ===============================
    results = search_web(text)
    return summarize(results)
