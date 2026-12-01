def detect_emotion(text):

    text = text.lower()

    sad_words = [
        "sad",
        "depressed",
        "mood off",
        "cry",
        "alone"
    ]

    angry_words = [
        "angry",
        "hate",
        "annoyed",
        "frustrated"
    ]

    happy_words = [
        "happy",
        "excited",
        "good",
        "great"
    ]

    for w in sad_words:
        if w in text:
            return "sad"

    for w in angry_words:
        if w in text:
            return "angry"

    for w in happy_words:
        if w in text:
            return "happy"

    return "neutral"
