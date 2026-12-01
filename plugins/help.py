from telethon import events
from telethon import events as tele_events

from core.registry import LOADED_PLUGINS


# =====================
# COMMAND EXTRACTOR
# =====================
def extract_commands(module):
    cmds = set()

    for obj in module.__dict__.values():
        builders = getattr(obj, "__dict__", {}).get("_event_builders", [])

        for builder in builders:
            if isinstance(builder, tele_events.NewMessage):
                pat = builder.pattern
                if not pat:
                    continue

                try:
                    raw = pat.pattern
                except Exception:
                    continue

                if raw.startswith(r"\."):
                    cmd = raw.replace(r"\.", ".")
                    cmd = cmd.replace("$", "")
                    cmds.add(cmd)

    return sorted(cmds)


# =====================
# HELP COMMAND
# =====================
def setup(client):

    @client.on(events.NewMessage(outgoing=True, pattern=r"\.help(?: (.*))?$"))
    async def help_cmd(event):

        # ❌ ignore bot client
        me = await client.get_me()
        if me.bot:
            return

        arg = event.pattern_match.group(1)

        # =====================
        # MAIN HELP
        # =====================
        if not arg:
            if not LOADED_PLUGINS:
                await event.edit("⚠️ No plugins loaded.")
                return

            text = "📖 **Azura Help Menu**\n\n"
            for name in sorted(LOADED_PLUGINS.keys()):
                text += f"• `{name}`\n"

            text += "\nUse `.help <plugin>` to view commands."
            await event.edit(text)
            return

        # =====================
        # PLUGIN HELP
        # =====================
        plugin = arg.lower()

        if plugin not in LOADED_PLUGINS:
            await event.edit("❌ Plugin not found.")
            return

        module = LOADED_PLUGINS[plugin]
        cmds = extract_commands(module)

        if not cmds:
            await event.edit("ℹ️ No commands found in this plugin.")
            return

        text = f"📦 **{plugin.upper()} Commands**\n\n"
        for c in cmds:
            text += f"`{c}`\n"

        await event.edit(text)
