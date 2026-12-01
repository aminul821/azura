import json
import os

MEMORY_FILE = "azura_core/user_memory.json"
HISTORY_FILE = "azura_core/conversation_history.json"

# =========================
# LOAD JSON
# =========================
def load_json(path, default):

    try:
        if os.path.exists(path):
            with open(path, "r") as f:
                return json.load(f)
    except:
        pass

    return default

# =========================
# SAVE JSON
# =========================
def save_json(path, data):

    with open(path, "w") as f:
        json.dump(data, f, indent=2)

# =========================
# USER MEMORY
# =========================
def get_user_memory(user_id):

    memory = load_json(MEMORY_FILE, {})

    if str(user_id) not in memory:

        memory[str(user_id)] = {
            "name": "",
            "mood": "neutral",
            "relationship": 1,
            "topics": []
        }

        save_json(MEMORY_FILE, memory)

    return memory[str(user_id)]

# =========================
# UPDATE MEMORY
# =========================
def update_memory(user_id, key, value):

    memory = load_json(MEMORY_FILE, {})

    if str(user_id) not in memory:
        memory[str(user_id)] = {}

    memory[str(user_id)][key] = value

    save_json(MEMORY_FILE, memory)

# =========================
# ADD TOPIC
# =========================
def add_topic(user_id, topic):

    memory = load_json(MEMORY_FILE, {})

    if str(user_id) not in memory:
        return

    topics = memory[str(user_id)].get("topics", [])

    if topic not in topics:
        topics.append(topic)

    memory[str(user_id)]["topics"] = topics[-10:]

    save_json(MEMORY_FILE, memory)

# =========================
# RELATIONSHIP
# =========================
def increase_relationship(user_id):

    memory = load_json(MEMORY_FILE, {})

    if str(user_id) not in memory:
        return

    level = memory[str(user_id)].get("relationship", 1)

    memory[str(user_id)]["relationship"] = min(level + 1, 10)

    save_json(MEMORY_FILE, memory)

# =========================
# HISTORY
# =========================
def add_history(user_id, role, text):

    history = load_json(HISTORY_FILE, {})

    if str(user_id) not in history:
        history[str(user_id)] = []

    history[str(user_id)].append({
        "role": role,
        "text": text
    })

    # keep last 15 msgs
    history[str(user_id)] = history[str(user_id)][-15:]

    save_json(HISTORY_FILE, history)

# =========================
# GET HISTORY
# =========================
def get_history(user_id):

    history = load_json(HISTORY_FILE, {})

    return history.get(str(user_id), [])
