# Azura Telegram Userbot

Azura is a Telethon-based userbot with a separate helper bot. The user account(s)
run the commands and plugins; the helper bot is used for startup and DM logging.

## Features

- Moderation and cleanup: `.ban`, `.unban`, `.mute`, `.unmute`, `.tmute 10m`,
  `.promote`, `.demote`, `.pin`, `.del`, and `.purge`
- Account utilities: `.help`, `.intro`, `.id`, `.whois`, `.profile`, `.uname`,
  `.health`, `.uptime`, and `.restart`
- Messaging: AFK replies, PM approval (`.allow` / `.disallow`), translation
  (`.tr`), news (`.news`), and web research (`.ask` / `.askh`)
- Media and extras: `.song`, `.lyrics`, `.tg`, `.ping`, `.addping`, `.adddm`,
  animations, mention analytics, group logging, and special-user replies

Some optional integrations need their own API key. Without a Groq key, AFK
replies use the built-in fallback; without a News API key, news uses RSS feeds.
Music conversion requires FFmpeg. Experimental code under `azura_ai/`,
`azura_core/`, and `core/` is not wired into the running userbot.

## Configure

1. Create a Telegram API application at <https://my.telegram.org> and a helper
   bot with BotFather. Add the helper bot to the log group and allow it to send
   messages there.
2. Copy `.env.example` to `.env` and set `API_ID`, `API_HASH`, `BOT_TOKEN`, and
   `LOG_GROUP_ID`. Set `SESSION_NAMES=main` for one user account, or provide
   comma-separated names such as `main,alt` for multiple accounts.
3. Keep `.env` private. Telegram session files are authentication credentials;
   never share or commit them.

## Run with Docker Compose

Build the image and authenticate the configured user accounts interactively:

```sh
docker compose build
docker compose run --rm azura
```

Enter the phone number and Telegram login code when prompted. After each
configured account has logged in and Azura is running, press Ctrl+C. Session
files and runtime JSON data are retained in the `azura-state` Docker volume.
Start the service in the background:

```sh
docker compose up -d
docker compose logs -f
```

Stop it with `docker compose down`. Back up the `azura-state` volume; losing it
requires logging in again. FFmpeg and NLTK sentence-tokenizer data are installed
in the image.

## Run directly with Python

Python 3.10+ and FFmpeg are required.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m nltk.downloader punkt punkt_tab
cp .env.example .env
python main.py
```

The first run prompts for Telegram login details. Stop it after authentication;
then start it under a process manager such as systemd or Docker to keep it
running and restart it after failures.

## Notes

- Commands are sent from the logged-in user account. Admin commands require the
  account to have the corresponding group permissions.
- `.log` enables group event logging only until the process restarts.
- Startup loads each plugin on every configured user account. The helper bot is
  deliberately not given user-facing plugin handlers.
- If Telegram credentials were previously committed to a public repository,
  replace or revoke them where possible and keep the new values only in `.env`.
