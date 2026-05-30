# Telegram Group Manager Bot

A clean group management bot that:
- Deletes join/leave system messages silently
- Sends a customizable welcome message to new members
- Gives each new member a personal invite link
- Tracks invites — grants channel access after 1 (or N) invites

---

## Quick Start

### 1. Create your bot
1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot` and follow the steps
3. Copy the **bot token** you receive

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Set your bot token
**Mac/Linux:**
```bash
export BOT_TOKEN="your_token_here"
```
**Windows (Command Prompt):**
```cmd
set BOT_TOKEN=your_token_here
```

### 4. Add the bot to your group
- Add the bot as an **admin** with these permissions:
  - Delete messages
  - Invite users via link
  - Manage chat

### 5. Add yourself as an admin
Edit `config.json` and put your Telegram user ID in `admin_ids`:
```json
{
  "admin_ids": [123456789]
}
```
> Don't know your user ID? Message [@userinfobot](https://t.me/userinfobot) on Telegram.

### 6. Enable ChatMember updates in BotFather
Send `/setprivacy` to @BotFather → select your bot → **Disable**

### 7. Run the bot
```bash
python bot.py
```

---

## Admin Commands

| Command | Description |
|---|---|
| `/start` | Show admin help panel |
| `/setwelcome <message>` | Set the welcome message |
| `/addchannel <channel_id>` | Add a reward channel |
| `/removechannel <channel_id>` | Remove a reward channel |
| `/listchannels` | List all reward channels |
| `/setinvites <number>` | How many invites needed (default: 1) |
| `/addadmin <user_id>` | Add another admin |
| `/stats` | Show invite leaderboard |
| `/resetuser <user_id>` | Reset a user's invite count |

---

## Welcome Message Placeholders

Use these in `/setwelcome`:

| Placeholder | Replaced with |
|---|---|
| `{name}` | User's full name |
| `{username}` | @username (or full name if none) |
| `{invite_link}` | Their personal invite link |

**Example:**
```
/setwelcome Hey {name}! 👋 Share your link {invite_link} with a friend to unlock our VIP channel.
```

---

## Setting Up Reward Channels

1. Get the channel ID (forward a message to [@userinfobot](https://t.me/userinfobot) or use `/stats` in the channel)
2. Add the bot as **admin** in the reward channel (needs invite permission)
3. Run `/addchannel -100xxxxxxxxxx` in your main group

When a user reaches the required invite count, the bot will DM them a one-time access link to every reward channel.

---

## Running 24/7

**With screen (Linux/Mac):**
```bash
screen -S tgbot
python bot.py
# Ctrl+A then D to detach
```

**With systemd (Linux):**
Create `/etc/systemd/system/tgbot.service`:
```ini
[Unit]
Description=Telegram Group Bot

[Service]
WorkingDirectory=/path/to/telegram-bot
ExecStart=/usr/bin/python3 bot.py
Restart=always
Environment=BOT_TOKEN=your_token_here

[Install]
WantedBy=multi-user.target
```
Then: `sudo systemctl enable tgbot && sudo systemctl start tgbot`
