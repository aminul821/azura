from telethon import events

from config import ASSISTANT_NAME


def setup(client):
    @client.on(events.NewMessage(outgoing=True, pattern=r"\.update$"))
    async def update_command(event):
        await event.edit(
            f"⬆️ **Update {ASSISTANT_NAME} from the host, then restart it.**\n\n"
            "For WSL PowerShell:\n"
            "`wsl -d Ubuntu -- bash -lc \"cd ~/azura && git pull && "
            "COMPOSE_BAKE=false docker compose up -d --build\"`\n\n"
            "For Linux/macOS:\n"
            "`git pull && COMPOSE_BAKE=false docker compose up -d --build`\n\n"
            "After the new container starts, `.restart` is not needed."
        )
