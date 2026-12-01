from brain import get_reply, mark_bad, auto_learn

last_input = ""
last_reply = ""
learning_mode = False

while True:
    msg = input("You: ")

    # ===============================
    # AUTO LEARNING MODE
    # ===============================
    if learning_mode:
        auto_learn(last_input, msg)
        mark_bad(last_reply)

        print("Azura: Got it, ab yaad rahega 😊")

        learning_mode = False
        continue

    # ===============================
    # TRIGGER LEARNING
    # ===============================
    if msg.lower() in [
        "ye kya reply hai",
        "galat hai",
        "aisa nahi bolte",
        "samajh nahi aaya",
        "bekar reply"
    ]:
        learning_mode = True
        print("Azura: Achha, sahi reply batao 🙂")
        continue

    # ===============================
    # NORMAL CHAT
    # ===============================
    reply = get_reply(msg)

    print("Azura:", reply)

    # save last interaction
    last_input = msg
    last_reply = reply
