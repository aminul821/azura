import re

from telethon import events

from core.registry import LOADED_PLUGINS


def extract_commands(client, module):
    commands = set()
    for callback, builder in client.list_event_handlers():
        if callback.__module__ != module.__name__:
            continue
        if not isinstance(builder, events.NewMessage) or not builder.outgoing:
            continue

        pattern = getattr(builder.pattern, "__self__", None)
        if pattern is None:
            continue

        for match in re.finditer(
            r"\\\.\(?([A-Za-z][A-Za-z0-9_]*(?:\|[A-Za-z][A-Za-z0-9_]*)*)",
            pattern.pattern,
        ):
            commands.update(f".{name}" for name in match.group(1).split("|"))

    return sorted(commands)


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
        cmds = extract_commands(client, module)

        if not cmds:
            await event.edit("ℹ️ No commands found in this plugin.")
            return

        text = f"📦 **{plugin.upper()} Commands**\n\n"
        for c in cmds:
            text += f"`{c}`\n"

        await event.edit(text)
