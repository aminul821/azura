from telethon import events
from azura_core.azura_ai import ask_azura

# =========================
def setup(client):

    @client.on(events.NewMessage(incoming=True))
    async def azura_handler(event):

        text = event.raw_text or ""

        # trigger
        if not text.lower().startswith("azura"):
            return

        # remove trigger word
        query = text[5:].strip()

        if not query:
            return

        sender = await event.get_sender()

        user_id = sender.id
        username = sender.first_name or "Unknown"

        # typing
        async with client.action(event.chat_id, "typing"):

            reply = await ask_azura(
                user_id,
                username,
                query
            )

        await event.reply(reply)
