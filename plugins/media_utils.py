import re

from storage import get_gif

TELEGRAM_POST_URL = re.compile(
    r"^https?://(?:www\.)?t\.me/([A-Za-z0-9_]+)/(\d+)(?:\?.*)?$"
)


async def resolve_saved_media(client, key):
    source = get_gif(key)
    if not source:
        return None

    match = TELEGRAM_POST_URL.fullmatch(source.strip())
    if not match:
        return source

    channel_name, message_id = match.groups()
    channel = await client.get_entity(channel_name)
    message = await client.get_messages(channel, ids=int(message_id))
    if message is None or not message.media:
        raise ValueError(f"Telegram storage post for {key} has no media.")
    return message.media
