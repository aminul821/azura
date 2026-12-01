import re

from telethon import events

from core.registry import LOADED_PLUGINS

PLUGIN_DESCRIPTIONS = {
    "add": "Manage the trusted special-user list.",
    "admin": "Moderate members in groups where the account has admin rights.",
    "afk": "Set or clear AFK status and reply to incoming messages.",
    "analytics": "Track and review mentions directed at the owner.",
    "animatons": "Send animated reactions and text effects.",
    "ask_azura": "Search multiple web sources to answer a question.",
    "auto_downloafer": "Automatically return supported video links sent in DMs.",
    "azura": "Reply to special users when they mention Azura in a DM.",
    "azura_special": "Special-user replies and Azura mood controls.",
    "gif_manager": "Set the GIF/media used by ping and PM warnings.",
    "group_logger": "Enable group join, leave, delete, and admin-change logs.",
    "health": "Show process health, resource use, and uptime.",
    "help": "List loaded plugins or show their command descriptions.",
    "hidden": "Private hidden interactions for configured special users.",
    "intro": "Show Azura's introduction and feature overview.",
    "logger": "Log incoming private messages and mentions to the log group.",
    "music": "Search/download songs and look up lyrics.",
    "news": "Fetch headlines or search recent news by topic.",
    "ping": "Measure Telegram round-trip latency and send the configured GIF.",
    "pm_permit": "Approve, deny, and manage private-message access.",
    "purge": "Delete a replied-to message or a range of messages.",
    "restart": "Restart the running Azura process.",
    "summary": "Summarize recent messages from a selected group.",
    "telegraph": "Upload replied-to media to the configured Telegram channel.",
    "translate": "Translate inline text or a replied-to message.",
    "update": "Print host-side instructions to pull and rebuild Azura.",
    "userinfo": "Look up Telegram user IDs, profiles, and public details.",
}

COMMAND_DESCRIPTIONS = {
    ".a": "Approve this DM user or the replied-to user.",
    ".add": "Add the current DM user to the special-user list.",
    ".adddm": "Set a Telegram storage post link or direct media URL for PM warnings.",
    ".addping": "Set a Telegram storage post link or direct media URL for `.ping`.",
    ".allow": "Approve this DM user, a replied-to user, or a supplied ID/username.",
    ".ask": "Search multiple sources and summarize an answer.",
    ".askh": "Search multiple sources and return the answer in Hindi.",
    ".ban": "Ban the replied-to member from this group.",
    ".brain": "Show the brain-loading animation.",
    ".bomb": "Show the bomb countdown animation.",
    ".count": "Play the counting animation.",
    ".cry": "Play the crying animation.",
    ".da": "Revoke PM approval for this or the replied-to user.",
    ".del": "Delete the replied-to message.",
    ".demote": "Remove admin rights from the replied-to member.",
    ".disallow": "Revoke PM approval for this or the replied-to user.",
    ".health": "Show uptime, memory use, and CPU use.",
    ".help": "List plugins, or use `.help <plugin>` for command details.",
    ".hack": "Show the simulated hacking animation.",
    ".id": "Show the current chat ID and the target user ID.",
    ".info": "Show profile information for the target user.",
    ".intro": "Show Azura's feature introduction.",
    ".list": "List special users.",
    ".loading": "Show the loading animation.",
    ".lmao": "Play the laughing animation.",
    ".log": "Enable group event logging until Azura restarts.",
    ".lol": "Play the short laughing animation.",
    ".love": "Play the heart animation.",
    ".lyrics": "Search for a song's lyrics; requires `GENIUS_TOKEN`.",
    ".mute": "Mute the replied-to member.",
    ".news": "List headlines or search a topic; `.news <number>` opens a result.",
    ".pin": "Pin the replied-to message.",
    ".ping": "Measure Telegram round-trip latency; may include configured media.",
    ".pmblock": "Denylist and block a user by reply, ID, or username.",
    ".pmresetwarns": "Reset PM warnings for a user by reply, ID, or username.",
    ".pmsetwarns": "Show or set the auto-block warning limit (1–20).",
    ".pmstatus": "Show this DM's approval, deny, and warning status.",
    ".pmusers": "List approved and denylisted user IDs.",
    ".pmwarns": "List users with pending PM warnings.",
    ".pmunblock": "Remove a user from the denylist and unblock all active accounts.",
    ".profile": "Show profile details and the latest profile photo.",
    ".promote": "Promote the replied-to member to admin.",
    ".purge": "Delete messages from the replied-to message through this command.",
    ".remove": "Remove the current DM user from the special-user list.",
    ".restart": "Restart the current Azura process.",
    ".rip": "Play the RIP animation.",
    ".set": "Select the current group for `.summary`.",
    ".song": "Search and send an audio track; requires FFmpeg.",
    ".stats": "Show the top users who mention or reply to the owner.",
    ".summary": "Summarize recent messages in the selected group.",
    ".tg": "Upload replied-to media to the public Telegram channel and return its link.",
    ".thinking": "Show the thinking animation.",
    ".tmute": "Temporarily mute the replied-to member (e.g. `.tmute 10m`).",
    ".tr": "Translate inline text or a replied-to message.",
    ".type": "Show the typing animation.",
    ".uname": "Send the target user ID to the username-history lookup bot.",
    ".unban": "Unban the replied-to member.",
    ".unmute": "Unmute the replied-to member.",
    ".uptime": "Show process uptime and resource use.",
    ".update": "Print the host-side command to pull and rebuild Azura.",
    ".whois": "Show detailed information for the target user.",
}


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
                description = PLUGIN_DESCRIPTIONS.get(name, "Plugin features.")
                text += f"• `{name}` — {description}\n"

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
            description = PLUGIN_DESCRIPTIONS.get(plugin, "Plugin features.")
            await event.edit(
                f"📦 **{plugin.upper()}**\n\n{description}\n\n"
                "ℹ️ This plugin runs automatically; it has no outgoing commands."
            )
            return

        description = PLUGIN_DESCRIPTIONS.get(plugin, "Plugin commands.")
        text = f"📦 **{plugin.upper()} Commands**\n\n{description}\n\n"
        for c in cmds:
            command_description = COMMAND_DESCRIPTIONS.get(
                c,
                "Run this command in the relevant chat.",
            )
            text += f"• `{c}` — {command_description}\n"

        await event.edit(text)
