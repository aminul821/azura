# plugins/translate.py

from telethon import events
from deep_translator import GoogleTranslator
import logging

logger = logging.getLogger("Azura")

# ---------------------------
# Supported languages list
# ---------------------------
LANGUAGES = {
    "hi": "Hindi (India)",
    "en": "English",
    "ur": "Urdu (Pakistan)",
    "ar": "Arabic",
    "bn": "Bengali (India/Bangladesh)",
    "fr": "French (France)",
    "es": "Spanish (Spain)",
    "de": "German (Germany)",
    "it": "Italian (Italy)",
    "pt": "Portuguese (Portugal/Brazil)",
    "ru": "Russian (Russia)",
    "zh-cn": "Chinese Simplified (China)",
    "zh-tw": "Chinese Traditional (Taiwan)",
    "ja": "Japanese (Japan)",
    "ko": "Korean (South Korea)",
    "tr": "Turkish (Turkey)",
    "fa": "Persian / Farsi (Iran)",
    "id": "Indonesian (Indonesia)",
    "ms": "Malay (Malaysia)",
    "th": "Thai (Thailand)",
    "ta": "Tamil (India)",
    "te": "Telugu (India)",
    "ml": "Malayalam (India)",
    "kn": "Kannada (India)",
    "mr": "Marathi (India)",
    "gu": "Gujarati (India)",
    "pa": "Punjabi (India)",
    "ne": "Nepali (Nepal)",
    "si": "Sinhala (Sri Lanka)",
    "sv": "Swedish (Sweden)",
    "nl": "Dutch (Netherlands)",
    "pl": "Polish (Poland)",
    "uk": "Ukrainian (Ukraine)"
}


def translate_text(text, lang):
    try:
        return GoogleTranslator(source="auto", target=lang).translate(text)
    except Exception as e:
        logger.warning(f"Translation failed: {e}")
        return None


def language_help_text():
    lines = ["🌍 **Supported Languages & Codes**:\n"]
    for code, name in sorted(LANGUAGES.items()):
        lines.append(f"• `{code}` → {name}")
    lines.append("\nUsage examples:")
    lines.append("`.tr hi Hello world`")
    lines.append("Reply + `.tr ur`")
    lines.append("\n— Powered by **Azura ✨**")
    return "\n".join(lines)


def setup(client):

    @client.on(events.NewMessage(
        outgoing=True,
        pattern=r"^\.tr(?:\s+(\w[\w-]*))?(?:\s+(.+))?$",
    ))
    async def translate_handler(event):
        lang = event.pattern_match.group(1)
        inline_text = event.pattern_match.group(2)

        # 🔹 Help mode
        if lang == "help" or not lang:
            await event.reply(language_help_text())
            return

        if lang not in LANGUAGES:
            await event.reply(
                f"❌ Unknown language code: `{lang}`\n"
                "Use `.tr help` to see all supported languages.\n\n"
                "— Powered by **Azura ✨**"
            )
            return

        text_to_translate = None

        # 🔹 Reply mode
        if event.is_reply:
            reply_msg = await event.get_reply_message()
            if reply_msg and reply_msg.text:
                text_to_translate = reply_msg.text

        # 🔹 Inline mode
        if inline_text:
            text_to_translate = inline_text

        if not text_to_translate:
            await event.reply(
                "❌ Translate karne ke liye text missing hai.\n\n"
                "Examples:\n"
                "`.tr hi Hello world`\n"
                "Reply + `.tr ur`\n\n"
                "— Powered by **Azura ✨**"
            )
            return

        translated = translate_text(text_to_translate, lang)

        if not translated:
            await event.reply("❌ Translation failed.")
            return

        reply = (
            f"🌐 **Translated to {LANGUAGES[lang]}**:\n\n"
            f"{translated}\n\n"
            "— Powered by **Azura ✨**"
        )

        await event.reply(reply)
