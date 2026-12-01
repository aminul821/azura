from config import OWNER_ID, OWNER_NAME, OWNER_USERNAME
from core.persona import AZURA_PERSONA

def build_prompt(user_id, user_message, afk_state=False):
    owner_info = f"""
Owner Info:
Name: {OWNER_NAME}
Username: @{OWNER_USERNAME}
Telegram ID: {OWNER_ID}
"""

    afk_info = ""
    if afk_state:
        afk_info = "\nOwner is currently AFK. Handle politely.\n"

    final_prompt = f"""
{AZURA_PERSONA}

{owner_info}
{afk_info}

User says:
{user_message}

Respond strictly as Azura.
"""
    return final_prompt
