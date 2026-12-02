# Azura Telegram Userbot

Azura runs one or two Telegram **user accounts** plus a separate Telegram
**helper bot**. User accounts execute the plugins; the helper bot manages
QR-based session login and sends logs. Account sessions are stored as private
Telethon session files in the persistent `azura-state` volume. Azura does not
send session strings, login codes, or 2FA passwords through bot chat.

## What you need

- A Telegram API application from <https://my.telegram.org> (`API_ID` and
  `API_HASH`).
- A helper bot created with [@BotFather](https://t.me/BotFather) (`BOT_TOKEN`).
- Your numeric Telegram user ID (`OWNER_ID`); you can look it up with a trusted
  Telegram ID bot or from an existing authorized account.
- A Telegram group for logs. Add the helper bot and give it permission to send
  messages. The group ID is normally a negative number beginning with `-100`.
- Docker with Docker Compose, or Python 3.10+ and FFmpeg for a direct install.

## Configure

Copy `.env.example` to `.env` and fill in the required values:

```dotenv
API_ID=123456
API_HASH=your_telegram_api_hash
BOT_TOKEN=123456:your_bot_token
OWNER_ID=123456789
LOG_GROUP_ID=-1001234567890
TG_STORAGE_CHANNEL=your_public_media_channel
SESSION_NAMES=main,alt
```

`OWNER_ID` is the administrator allowed to manage sessions through the helper
bot. It is not the user account's session ID. Azura learns each account's
identity after that account authorizes. `SESSION_NAMES` defines one or two
session slots; use `main` for one account or `main,alt` for two. Do not put
phone numbers, login codes, API hashes, bot tokens, or session files in GitHub.

Optional API keys enable integrations:

```dotenv
NEWS_API_KEY=
GROQ_API_KEY=
GROQ_PRIMARY_MODEL=llama-3.3-70b-versatile
GROQ_FAST_MODEL=llama-3.1-8b-instant
GEMINI_API_KEY=
GEMINI_MODEL=
OPENROUTER_API_KEY=
OPENROUTER_MODEL=openrouter/free
GENIUS_TOKEN=
```

News falls back to public RSS feeds without `NEWS_API_KEY`. AI routes through
Groq first, then optional Gemini and OpenRouter providers; configure only the
providers you intend to use. The same short, in-memory conversation history and
Azura personality are passed to every provider, so model fallback does not reset
the current conversation. AFK replies use a built-in response if no AI provider
is available. `.lyrics` needs `GENIUS_TOKEN`.
`.song` needs FFmpeg, which is included in the Docker image.

`MAX_PM_WARN` sets the initial PM warning limit (default `3`). The owner can
change it at runtime with `.pmsetwarns <1-20>`; that override is persisted in
`data.json` across restarts.

## Deploy with Docker Compose

From the repository directory:

```sh
cp .env.example .env
# Edit .env and set the required values above.
docker compose build
docker compose up -d
docker compose logs -f
```

Open a **private chat** with your helper bot and press **Start** (send `/start`).
Then use these owner-only bot commands:

- `/sessions` — show configured slots and login status
- `/login main` — create a QR code for the `main` account
- `/login alt` — create a QR code for the second account, if configured
- `/cancel_login main` — cancel a pending QR login

Scan the QR code in the Telegram app for the account being added: **Settings >
Devices > Link Desktop Device**. Keep the QR private; anyone who scans it may
authorize that Telegram account on the server. After authorization, the session
is saved to the Docker volume and Azura starts that account's plugins. Repeat
with `/login alt` for a second account. No account IDs need to be typed in;
the account identity is read from the authorized session.

If both accounts support QR login, run `/login main`, scan it with the first
account, then run `/login alt` and scan it with the second. If either account
requires a 2FA password, use the trusted-terminal fallback below for that
slot; Azura will not collect passwords in bot chat. To stop the service, run
`docker compose down`. Back up the `azura-state` volume securely; losing it
requires authorizing the accounts again.

### Windows PowerShell with WSL 2

Install WSL from an **Administrator PowerShell** window, then restart Windows
if prompted:

```powershell
wsl --install -d Ubuntu
```

Complete Ubuntu's first-run username/password setup. Install Docker Desktop for
Windows, select the WSL 2 engine, and enable **Settings > Resources > WSL
Integration > Ubuntu**. Keep the repository and session volume in Ubuntu's
Linux filesystem (under `~/`), not `/mnt/c`, to avoid slow file access and
SQLite session-file locking issues.

Run these commands in PowerShell to clone and configure Azura inside Ubuntu:

```powershell
wsl -d Ubuntu -- bash -lc "sudo apt-get update && sudo apt-get install -y git"
wsl -d Ubuntu -- bash -lc "cd ~ && git clone https://github.com/aminul821/azura.git"
wsl -d Ubuntu -- bash -lc "cd ~/azura && cp .env.example .env && nano .env"
```

Fill out `.env` in the `nano` editor, save with **Ctrl+O**, press **Enter**, and
exit with **Ctrl+X**. Then build and start the service from PowerShell:

```powershell
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose version && docker compose build && docker compose up -d"
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose logs -f"
```

Open the helper bot in Telegram, send `/start`, then use `/sessions` and
`/login main` (and `/login alt` if configured) to authorize accounts by QR.
Manage the service later from PowerShell:

```powershell
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose logs -f"
wsl -d Ubuntu -- bash -lc "cd ~/azura && git pull && COMPOSE_BAKE=false docker compose up -d --build"
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose restart"
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose down"
```

The `.update` user command prints the host-side update instruction because
Docker image builds must be run by Docker Compose on the host. Once
`docker compose up -d --build` has started the updated container, no separate
`.restart` command is needed. `.restart` remains available for restarting the
current process without pulling code or rebuilding the image.

If your Ubuntu distro has a different name, get it with `wsl --list --quiet`
and replace `Ubuntu` in these commands. If Docker Desktop's WSL integration is
disabled, `docker compose` will not be available inside Ubuntu.

#### Fix `permission denied` connecting to `/var/run/docker.sock`

Choose **one** Docker setup:

- **Docker Desktop (recommended):** Make sure Docker Desktop is running, its
  WSL 2 engine is enabled, and **Settings > Resources > WSL Integration >
  Ubuntu** is on. Then restart WSL from PowerShell:

  ```powershell
  wsl --shutdown
  wsl -d Ubuntu -- bash -lc "docker info"
  ```

- **Docker Engine installed inside Ubuntu:** Start it and add your Ubuntu user
  to the Docker socket group. The Docker group grants root-equivalent access;
  only do this for a trusted account:

  ```powershell
  wsl -d Ubuntu -- bash -lc "sudo service docker start"
  wsl -d Ubuntu -- bash -lc "sudo usermod -aG docker `$USER"
  wsl --shutdown
  wsl -d Ubuntu -- bash -lc "id -nG && docker info"
  ```

  If `docker info` still reports permission denied, inspect the socket owner
  with `ls -l /var/run/docker.sock` and make sure your user belongs to its
  group. Avoid running the entire bot as root just to work around socket
  permissions. Don't run the Ubuntu Engine and Docker Desktop integration
  against the same distro at the same time.

The `buildx isn't installed` Bake warning is separate from socket permissions.
It is safe to disable Compose Bake for this project and use the standard
builder:

```powershell
wsl -d Ubuntu -- bash -lc "cd ~/azura && COMPOSE_BAKE=false docker compose build"
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose up -d"
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose logs -f"
```

### Trusted-terminal login fallback

Use this only on a trusted machine/terminal when an account requires 2FA. Stop
Azura first so the same session database is not opened by two processes. For
two accounts that both require 2FA, authorize both slots before starting Azura
again:

```sh
docker compose down
docker compose run --rm azura python /app/login.py main
docker compose run --rm azura python /app/login.py alt
docker compose up -d
```

If only one account needs the fallback, run `login.py` for that slot only. For
each slot, enter its phone number, Telegram login code, and 2FA password in the
terminal, never in a chat. Both sessions are saved to the same persistent
Docker volume; the final command starts Azura again.

For WSL, run the equivalent sequence in PowerShell, replacing `Ubuntu` if your
distro has a different name:

```powershell
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose down"
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose run --rm azura python /app/login.py main"
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose run --rm azura python /app/login.py alt"
wsl -d Ubuntu -- bash -lc "cd ~/azura && docker compose up -d"
```

## Run directly with Python

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m nltk.downloader punkt punkt_tab
cp .env.example .env
# Edit .env with the required values.
python main.py
```

Once running, authorize accounts by messaging the helper bot as described
above. For a terminal-based login instead, run `python login.py main` (or
`python login.py alt`) before starting `python main.py`. Keep the process under
a service manager so it restarts after host reboots.

## Log group and ping images

The helper bot must be a member of `LOG_GROUP_ID` and have permission to send
messages. The user accounts need to be able to access that group as well.
Incoming private messages, mentions, and startup/session events are sent there.
`.log` enables additional group join/leave/delete logs for the current process;
that selection resets on restart.

The `.tg` command stores replied-to media in a separate **public Telegram
channel** and returns a `t.me` link. Set `TG_STORAGE_CHANNEL` to the channel's
username without `@` and add the helper bot as an administrator with permission
to post. Anyone with the resulting link can view the uploaded media, so do not
use this for private content or your private log group.

To set a ping image/GIF, reply to it with `.tg`, then save the resulting public
Telegram post link from an authorized user account:

```text
.addping https://t.me/your_public_channel/123
```

Then `.ping` sends the saved media with its latency result. For the PM permit
warning, reply to the desired image/GIF with `.tg` and save its resulting post
link using `.adddm https://t.me/your_public_channel/124`. The `.addping` and
`.adddm` settings are independent. Direct media URLs are also supported.

The DM logger downloads attachments through the user account and re-uploads
them through the helper bot. This avoids passing a Telethon media reference
between different Telegram clients. If an attachment cannot be copied, the log
group receives the message details with a media-copy warning.

## Plugin commands

Commands are sent from an authorized user account, usually in the chat where
they should run. Moderation commands require the account to have the relevant
group permissions.

| Plugin | Commands / behavior |
|---|---|
| Help and intro | `.help`, `.help <plugin>`, `.intro` |
| Admin | Reply to a user: `.ban`, `.unban`, `.mute`, `.unmute`, `.tmute 10m`, `.promote`, `.demote`, `.pin` |
| Cleanup | Reply to a message: `.del` deletes it; `.purge` deletes messages from the replied-to message through the command |
| AFK | `.afk [reason]`; auto-AFK after inactivity; replies in private chats and when mentioned/replied to in groups |
| Ping and health | `.ping`, `.health`, `.uptime` |
| User info | `.id`, `.whois`, `.profile`, `.info`, `.uname`; reply to a user or pass a username/ID where supported |
| News | `.news [topic]` lists headlines; `.news 3` opens item 3 from your latest list |
| AI chat | `.ai <message>`, `.chat <message>`, or `.azura <message>`; `.aiclear`; `.aistatus`; `.ai start afk [reason]`; `.ai stop afk`; `.ai azura intro do`; private DMs containing “azura” receive an AI reply |\n| Research and translation | `.ask <question>`, `.askh <question>`; `.tr <language-code> <text>`, `.tr help`, or reply to a message with `.tr <code>` |
| Music and media | `.song <name>`, `.lyrics <name>`, reply to media with `.tg` to create a public Telegram link |
| Media automation | Incoming YouTube/Instagram links in private chats are downloaded and returned |
| Ping/PM media | `.addping <Telegram post link>`, `.adddm <Telegram post link>`, or reply to a GIF/image with `.addpinpic` to set both |
| Special-user list | In a private chat, `.add`, `.remove`, `.list`; `.azura` replies to special users when they mention Azura |
| PM permit controls | `.allow`/`.a`, `.disallow`/`.da`, `.pmblock`, `.pmunblock`, `.pmstatus`, `.pmusers`, `.pmwarns`, `.pmresetwarns`, `.pmsetwarns <1-20>`; log-group Approve/Block buttons are owner-only |
| Group logging | `.log` enables group activity logging until the process restarts |
| Analytics | `.stats`, `.topmentions` |
| Summary | In a group, `.set` selects it; `.summary [12h] [user_id]` summarizes recent messages |
| Animations | `.lmao`, `.lol`, `.cry`, `.love`, `.rip`, `.type`, `.thinking`, `.brain`, `.hack`, `.bomb`, `.loading`, `.count` |
| Update and restart | `.update` prints the correct host-side pull/rebuild command; `.restart` restarts the current Azura process |

Some special-user replies are configured for specific IDs in plugin code and
are separate from the editable `.add` / `.remove` list. Experimental modules
under `azura_ai/`, `azura_core/`, and `core/` are not loaded by the current
runtime.

## Troubleshooting and safety

- If `/login` is unavailable, confirm the helper bot is running, you sent it
  `/start`, and `OWNER_ID` matches your numeric Telegram user ID.
- PM approvals and denylist entries are shared across both user accounts.
  Telegram's actual block/unblock action is applied account-by-account;
  `.pmunblock` removes a user from the shared denylist only after all active
  accounts can unblock them.
- If a slot is missing, add it to `SESSION_NAMES` (maximum two slots) and
  restart Azura.
- Check `docker compose logs -f` for API credentials, log-group permissions,
  or dependency errors.
- If `.tg` cannot upload, confirm `TG_STORAGE_CHANNEL` names a public channel
  and that the helper bot is an administrator allowed to post there.
- Never share QR codes, `.session` files, API credentials, bot tokens, login
  codes, or 2FA passwords. A Telegram session file grants access to its account.
- Optional AI/news/music features need their respective API keys or services;
  other core commands do not require those keys.
