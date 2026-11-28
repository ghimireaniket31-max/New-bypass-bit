# Zenus Discord Bypass Bot

Bypass link shorteners and ad-gate URLs directly in Discord.  
Uses **izen.lol** — **no API key required**.

---

## Features

| Command | Description |
|---|---|
| `/bypass <url>` | Bypass a single URL |
| `/bypass_batch <urls>` | Bypass up to 10 URLs at once |
| `/supported` | List all 100+ supported domains |
| `/help` | Show help |
| `!bypass`, `!bypass_batch` etc. | Same as slash commands |

---

## Supported Services (100+)

Linkvertise · Work.ink · Lootlabs · Lockr · Sub2Unlock ·  
Sub4Unlock · Rekonise · Pastebin · Loot-Link · PandaDevelopment  
and 90+ more (run `/supported` in Discord to see the full list).

---

## Setup

### 1. Install Python 3.11+

Download from https://python.org

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create a Discord Application & Bot

1. Go to https://discord.com/developers/applications
2. Click **New Application** → give it a name → **Create**
3. Go to **Bot** (left sidebar) → click **Add Bot**
4. Under **Token** click **Reset Token** → copy the token
5. Under **Privileged Gateway Intents** enable:
   - ✅ **Message Content Intent**
6. Go to **OAuth2 → URL Generator**:
   - Scopes: `bot` + `applications.commands`
   - Bot Permissions: `Send Messages`, `Embed Links`, `Read Message History`
7. Copy the generated URL → open it → invite the bot to your server

### 4. Configure the bot

```bash
cp .env.example .env
```

Open `.env` and paste your bot token:

```
DISCORD_TOKEN=your_actual_token_here
```

### 5. Run the bot

```bash
python bot.py
```

You should see:
```
✅  Logged in as YourBot#1234 (ID: 123456789)
    Prefix : !    |    Slash commands synced
    Supports 107 domains via izen.lol
```

Slash commands appear in Discord within a few minutes.

---

## File Structure

```
zenus-discord-bot/
├── bot.py            ← Main Discord bot
├── bypass.py         ← izen.lol bypass engine (no API key needed)
├── requirements.txt  ← Python dependencies
├── .env.example      ← Config template
└── README.md         ← This file
```

---

## How It Works

Mirrors the official izen.lol Tampermonkey userscript flow in Python:

1. Your URL is encoded and sent to `izen.lol/userscript?url=...`
2. izen.lol processes the shortener and responds with the real URL
3. The bot extracts the destination from the `?redirect=` parameter
4. Result is displayed in a Discord embed

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `DISCORD_TOKEN not set` | Copy `.env.example` → `.env` and add your token |
| Slash commands not appearing | Wait 1–5 min after first run; commands need time to sync |
| `Domain not supported` | That site isn't in izen.lol's bypass list |
| Request timed out | izen.lol may be slow; try again in a moment |
