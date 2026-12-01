import time
import psutil
from telethon import events

START_TIME = time.time()
RESTARTS = 0

def human(sec):
    m, s = divmod(int(sec), 60)
    h, m = divmod(m, 60)
    return f"{h}h {m}m {s}s" if h else f"{m}m {s}s"

def setup(client):
    global RESTARTS
    RESTARTS += 1

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.(health|uptime)$"))
    async def health_cmd(e):
        p = psutil.Process()
        mem = p.memory_info().rss / (1024 ** 2)
        cpu = psutil.cpu_percent(interval=0.5)
        up = human(time.time() - START_TIME)

        txt = (
            "🩺 **Azura Health**\n\n"
            f"⏱ **Uptime:** {up}\n"
            f"🧠 **RAM:** {mem:.1f} MB\n"
            f"⚙️ **CPU:** {cpu:.1f}%\n"
            f"🔄 **Restarts:** {RESTARTS}\n\n"
            "Status: Stable ✅"
        )
        m = await e.respond(txt)
        await e.delete()
