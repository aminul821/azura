import asyncio

def setup_event_loop():
    """
    Python 3.13-safe event loop setup for Telethon
    """
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    return loop
