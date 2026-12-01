import json
import os
from openai import OpenAI

# ========= CONFIG =========
API_KEY = "YOUR_SECRET_HERE"

client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=API_KEY,
)

MEMORY_FILE = "memory.json"

# ========= LOAD MEMORY =========
if os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "r") as f:
        memory = json.load(f)
else:
    memory = {}

# ========= SAVE MEMORY =========
def save_memory():
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=2)

# ========= RESPONSE FUNCTION =========
def get_response(user_id, user_input):

    # create user memory if not exists
    if user_id not in memory:
        memory[user_id] = {
            "name": "Friend",
            "chat": []
        }

    user_data = memory[user_id]

    # ========= SYSTEM PROMPT =========
    messages = [
        {
            "role": "system",
            "content": f"""
You are Azura, a calm, extremely polite, warm and friendly AI assistant.

Your behavior:
- Always respectful and kind
- Speak like a gentle human
- Slight emotional warmth (like a caring friend)
- Keep answers natural, not robotic

STRICT RULES:
- NEVER write 'user:' or 'assistant:'
- NEVER create fake conversations
- ONLY respond to the latest user message
- Keep output clean and direct

User name: {user_data['name']}
"""
        }
    ]

    # add history (last 10 messages only to save tokens)
    messages += user_data["chat"][-10:]

    # add new message
    messages.append({"role": "user", "content": user_input})

    # ========= API CALL =========
    completion = client.chat.completions.create(
        model="HuggingFaceH4/zephyr-7b-beta:featherless-ai",
        messages=messages,
        temperature=0.7,
        max_tokens=300,
    )

    reply = completion.choices[0].message.content.strip()

    # ========= CLEAN OUTPUT =========
    reply = reply.replace("assistant:", "").replace("user:", "")

    # ========= NAME DETECTION =========
    if "my name is" in user_input.lower():
        name = user_input.lower().split("my name is")[-1].strip().title()
        user_data["name"] = name
        reply += f"\n\nIt's really nice to meet you, {name} 😊"

    # ========= SAVE CHAT =========
    user_data["chat"].append({"role": "user", "content": user_input})
    user_data["chat"].append({"role": "assistant", "content": reply})

    save_memory()

    return reply

# ========= MAIN =========
print("Azura AI is running... 💙")

USER_ID = "main_user"

while True:
    user_input = input("You: ")
    response = get_response(USER_ID, user_input)
    print("Azura:", response)
