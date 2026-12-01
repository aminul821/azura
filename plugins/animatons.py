from telethon import events
import asyncio
import random

# =====================
# ANIMATION FRAMES
# =====================

LMFAO_FRAMES = ["😂", "🤣", "😂🤣", "🤣😂", "😂🤣😂", "🤣😂🤣"]
LOL_FRAMES = ["😆", "😂", "🤣", "😹", "😆😂"]
CRY_FRAMES = ["😢", "😭", "😭😭", "😭😭😭"]
LOVE_FRAMES = ["❤️", "❤️😍", "😍❤️", "💖💖", "❤️‍🔥"]
RIP_FRAMES = ["💀", "⚰️", "🪦", "RIP 💀"]

TYPE_FRAMES = [
    "T",
    "Ty",
    "Typ",
    "Typi",
    "Typin",
    "Typing",
    "Typing.",
    "Typing..",
    "Typing..."
]

THINK_FRAMES = [
    "🤔",
    "🤔 Hmm",
    "🤔 Thinking",
    "🤔 Thinking.",
    "🤔 Thinking..",
    "🤔 Thinking..."
]

BRAIN_FRAMES = [
    "🧠",
    "🧠 Loading brain",
    "🧠 Loading brain.",
    "🧠 Loading brain..",
    "🧠 Loading brain...",
    "🧠 Brain loaded ✔️"
]

HACK_FRAMES = [
    "💻 Initializing hack...",
    "🔍 Scanning target...",
    "📡 Bypassing firewall...",
    "🔐 Cracking passwords...",
    "📂 Extracting data...",
    "⚠️ Avoiding detection...",
    "💣 Deploying payload...",
    "✅ Hack complete!",
]

BOMB_FRAMES = [
    "💣 Planting bomb...",
    "💣 Bomb armed...",
    "⏳ 3",
    "⏳ 2",
    "⏳ 1",
    "💥 BOOM!"
]

LOAD_FRAMES = [
    "⏳",
    "⏳⏳",
    "⏳⏳⏳",
    "⏳⏳⏳⏳",
    "✅ Loaded"
]

COUNT_FRAMES = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]


async def animate(event, frames, delay=0.6):
    msg = await event.edit(frames[0])
    for frame in frames[1:]:
        await asyncio.sleep(delay)
        try:
            msg = await msg.edit(frame)
        except Exception:
            break


def setup(client):

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.lmao$"))
    async def lmao(event):
        frames = [random.choice(LMFAO_FRAMES) for _ in range(12)]
        frames.append("🤣🤣🤣🤣🤣")
        await animate(event, frames, 0.4)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.lol$"))
    async def lol(event):
        frames = [random.choice(LOL_FRAMES) for _ in range(8)]
        frames.append("🤣")
        await animate(event, frames, 0.5)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.cry$"))
    async def cry(event):
        await animate(event, CRY_FRAMES, 0.8)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.love$"))
    async def love(event):
        await animate(event, LOVE_FRAMES, 0.6)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.rip$"))
    async def rip(event):
        await animate(event, RIP_FRAMES, 0.9)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.type$"))
    async def typing(event):
        await animate(event, TYPE_FRAMES, 0.4)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.thinking$"))
    async def thinking(event):
        await animate(event, THINK_FRAMES, 0.7)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.brain$"))
    async def brain(event):
        await animate(event, BRAIN_FRAMES, 0.6)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.hack$"))
    async def hack(event):
        await animate(event, HACK_FRAMES, 1)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.bomb$"))
    async def bomb(event):
        await animate(event, BOMB_FRAMES, 1)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.loading$"))
    async def loading(event):
        await animate(event, LOAD_FRAMES, 0.6)

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.count$"))
    async def count(event):
        await animate(event, COUNT_FRAMES, 0.7)
