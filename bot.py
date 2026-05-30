import asyncio
import logging
import json
import os
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ChatPermissions
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ChatMemberHandler,
    CallbackQueryHandler, ContextTypes, filters
)
from telegram.constants import ChatMemberStatus

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ── Load config ──────────────────────────────────────────────────────────────
CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "bot_token": "",
    "welcome_message": (
        "<blockquote>Welcome {username}! Share 1 time to display group 🖤</blockquote>"
    ),
    "invite_channel_ids": [],   # list of channel IDs users get access to after 1 invite
    "admin_ids": [],            # list of admin telegram user IDs
    "required_invites": 1,
    "invite_tracking": {},      # { "inviter_id": invite_count }
    "tracked_messages": {},     # { "chat_id": [message_id, ...] }
    "last_welcome_ids": {},     # { "chat_id": message_id } – only keep 1 welcome at a time
    "last_accepted_ids": {},    # { "chat_id": message_id } – only keep 1 accepted msg at a time
    "restricted_topics": [],    # list of topic thread IDs where messages get auto-deleted
    "banned_words": [           # words that trigger auto-delete
        "faggot", "fag", "nigger", "nigga", "hoe", "whore",
        "cp", "childporn", "trade", "trading"
    ]
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Merge with defaults for any missing keys
        merged = {**DEFAULT_CONFIG, **data}
        return merged
    return dict(DEFAULT_CONFIG)

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

config = load_config()

# Force the correct welcome message (prevents old config from overriding)
config["welcome_message"] = "{username}\n\n<blockquote>Share 1 time to display group \U0001f5a4</blockquote>"
config["required_invites"] = 1

# ── Helpers ───────────────────────────────────────────────────────────────────

def is_admin(user_id: int) -> bool:
    return user_id in config.get("admin_ids", [])

# 50 random usernames for auto-posting
RANDOM_USERNAMES = [
    "xqztt", "veltrix", "0nlyvoid", "666crybaby", "w4stedluv",
    "zxynull", "k1llswitxh", "moonflesh", "fatalbloom", "s0ulsick",
    "yrn777", "voidarchive", "tears4sale", "xanarchy999", "d3adlullaby",
    "nightcoreangel", "8allcurse", "pixelgrief", "gothmoney404", "xoxooverdose",
    "w1redheart", "glitchboyy", "vvitchcraft", "lunartrauma", "paranoia.exe",
    "bloodkissed", "fadedsaint", "xiluette", "haunt3d", "dethangel",
    "twinkstar999", "hellsync", "0bituary", "vampfeed", "crashoutluv",
    "runtheworld666", "cybercemetery", "starboyhell", "z0mbiek1ss", "ecstacyrain",
    "wraithmode", "vertigohaze", "fukluv", "oxygentheory", "s1lentvision",
    "catastrophik", "narcoticdream", "luvme2death", "xomadness", "ultrav1olence",
]

DISCORD_LINK = "https://discord.gg/uKSmrCWY"


GIF_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gif")


def get_random_gif_path() -> str | None:
    """Return a random file path from the gif/ folder, or None if empty."""
    if not os.path.isdir(GIF_FOLDER):
        return None
    files = [
        f for f in os.listdir(GIF_FOLDER)
        if os.path.isfile(os.path.join(GIF_FOLDER, f))
    ]
    if not files:
        return None
    return os.path.join(GIF_FOLDER, random.choice(files))


def format_welcome(user, invite_link: str, invite_count: int = 0, required: int = 1) -> str:
    name = user.full_name
    username = f"@{user.username}" if user.username else name

    required_suffix = "" if required == 1 else "s"

    return (
        config["welcome_message"]
        .replace("{name}", name)
        .replace("{username}", username)
        .replace("{invite_link}", invite_link)
        .replace("{invite_count}", str(invite_count))
        .replace("{required}", str(required))
        .replace("{required_suffix}", required_suffix)
    )


async def delete_message_after(context: ContextTypes.DEFAULT_TYPE):
    """Delete a scheduled message after a delay."""
    data = context.job.data
    try:
        await context.bot.delete_message(
            chat_id=data["chat_id"],
            message_id=data["message_id"],
        )
    except Exception:
        pass


async def auto_post_message(context: ContextTypes.DEFAULT_TYPE):
    """Post a random fake 'accepted' message every 20-30 seconds."""
    # Only post to chats that have been configured
    tracked = config.get("tracked_messages", {})
    if not tracked:
        return

    # Pick the first active chat
    for chat_key in tracked:
        chat_id = int(chat_key)
        break
    else:
        return

    random_name = random.choice(RANDOM_USERNAMES)
    required = config.get("required_invites", 5)
    bot_username = context.bot.username

    # Build a fake invite link for the button
    fake_link = f"https://t.me/{bot_username}?start=auto"
    vip_link = "https://t.me/boost?c=3995632543"

    # Build share URL
    share_text = f"Join Fast 🔥\n\n{fake_link}"
    share_url = f"tg://msg_url?url={fake_link}&text={share_text}"

    text = f"<blockquote><b>{random_name}</b> has been accepted to the group! 💋</blockquote>"

    # Delete the previous accepted message (only 1 at a time)
    last_accepted = config.setdefault("last_accepted_ids", {})
    old_id = last_accepted.get(str(chat_id))
    if old_id:
        for attempt in range(2):
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=old_id)
                break
            except Exception as e:
                if attempt == 0:
                    await asyncio.sleep(0.5)
                else:
                    logger.warning("Could not delete old accepted msg %s: %s", old_id, e)

    try:
        msg = await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="HTML",
        )
        track_message(chat_id, msg.message_id)
        # Store as the last accepted message
        last_accepted[str(chat_id)] = msg.message_id
        save_config(config)
    except Exception as e:
        logger.error("Auto-post error: %s", e)

async def auto_post_gif(context: ContextTypes.DEFAULT_TYPE):
    """Post a random GIF to the chat every 60 seconds, deleting all old GIFs."""
    tracked = config.get("tracked_messages", {})
    if not tracked:
        return

    for chat_key in tracked:
        chat_id = int(chat_key)
        break
    else:
        return

    # Delete ALL previous GIFs (keep only 1 at a time)
    last_gif = config.setdefault("last_gif_id", {})
    old_ids = last_gif.get(str(chat_id), [])
    if not isinstance(old_ids, list):
        old_ids = [old_ids] if old_ids else []
    # Try to delete each old GIF, with retries
    for old_id in old_ids:
        for attempt in range(3):
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=old_id)
                break
            except Exception:
                if attempt < 2:
                    await asyncio.sleep(1.0 * (attempt + 1))
    # Always clear the list to prevent accumulation of stale IDs
    last_gif[str(chat_id)] = []
    save_config(config)

    gif_path = get_random_gif_path()
    if not gif_path:
        return

    try:
        with open(gif_path, "rb") as gif_file:
            msg = await context.bot.send_animation(
                chat_id=chat_id,
                animation=gif_file,
            )
            track_message(chat_id, msg.message_id)
            last_gif[str(chat_id)] = [msg.message_id]
            save_config(config)
    except Exception as e:
        logger.warning("Auto-post GIF failed: %s", e)


# ── Handlers ──────────────────────────────────────────────────────────────────

def track_message(chat_id: int, message_id: int):
    """Track a message ID so it can be purged later."""
    tracked = config.setdefault("tracked_messages", {})
    chat_key = str(chat_id)
    if chat_key not in tracked:
        tracked[chat_key] = []
    tracked[chat_key].append(message_id)
    save_config(config)


async def delete_system_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Delete join/leave service messages automatically."""
    try:
        await update.message.delete()
    except Exception:
        pass


async def track_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Fires on ChatMember updates. Detects new members, sends welcome,
    and tracks who invited whom via the invite link.
    """
    result = update.chat_member
    if not result:
        return

    old_status = result.old_chat_member.status
    new_status = result.new_chat_member.status
    new_user   = result.new_chat_member.user

    # Only care about members who just joined
    joined = (
        old_status in (ChatMemberStatus.LEFT, ChatMemberStatus.BANNED)
        and new_status == ChatMemberStatus.MEMBER
    )
    if not joined or new_user.is_bot:
        return

    chat = update.effective_chat

    # ── Small stagger delay to avoid rate-limiting on rapid joins ─────────
    await asyncio.sleep(random.uniform(0.5, 2.0))

    # ── Track invite credit ──────────────────────────────────────────────────
    invite_link_used = result.invite_link
    if invite_link_used and invite_link_used.creator:
        inviter_id = str(invite_link_used.creator.id)
        tracking   = config.setdefault("invite_tracking", {})
        tracking[inviter_id] = tracking.get(inviter_id, 0) + 1
        save_config(config)

        # Check if inviter now meets the threshold
        required = config.get("required_invites", 1)
        if tracking[inviter_id] == required:
            await grant_channel_access(inviter_id, context, chat)

    # ── Send welcome message ─────────────────────────────────────────────────
    try:
        personal_link = await context.bot.create_chat_invite_link(
            chat_id=chat.id,
            name=f"Invite from {new_user.full_name}",
            creates_join_request=False,
        )
        link_text = personal_link.invite_link
    except Exception:
        link_text = "Contact an admin for your invite link."

    # Get invite progress for the new user
    tracking = config.get("invite_tracking", {})
    user_invites = tracking.get(str(new_user.id), 0)
    required = config.get("required_invites", 1)

    text = format_welcome(new_user, link_text, user_invites, required)

    # VIP Access button links to @fancycream1
    vip_link = "https://t.me/boost?c=3995632543"

    # Build share URL that opens Telegram's share/forward dialog
    share_text = f"Join Fast 🔥\n\n{link_text}"
    share_url = f"tg://msg_url?url={link_text}&text={share_text}"

    # Row 1: Share + VIP Access, Row 2: Backup + Invite Check
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📤 Share (0/1)",
                url=share_url
            ),
            InlineKeyboardButton(
                "👑 VIP ACCESS",
                url=vip_link
            ),
        ],
        [
            InlineKeyboardButton(
                "💬 Discord",
                url=DISCORD_LINK
            ),
            InlineKeyboardButton(
                "📋 INVITE-CHECK",
                callback_data=f"invite_check:{new_user.id}"
            ),
        ],
    ])

    # ── Delete the previous welcome messages (only 1 at a time) ───────────
    last_welcomes = config.setdefault("last_welcome_ids", {})
    chat_key = str(chat.id)
    old_ids = last_welcomes.get(chat_key, [])
    if old_ids:
        ids_list = old_ids if isinstance(old_ids, list) else [old_ids]
        for mid in ids_list:
            for attempt in range(3):  # retry up to 3 times
                try:
                    await context.bot.delete_message(chat_id=chat.id, message_id=mid)
                    break
                except Exception as e:
                    if attempt < 2:
                        await asyncio.sleep(1.0 * (attempt + 1))  # progressive delay
                    else:
                        logger.warning("Could not delete old welcome msg %s: %s", mid, e)

    # ── Send the text welcome message first ───────────────────────────────
    new_welcome_ids = []
    for attempt in range(3):
        try:
            msg = await context.bot.send_message(
                chat_id=chat.id,
                text=text,
                parse_mode="HTML",
                reply_markup=keyboard,
            )
            new_welcome_ids.append(msg.message_id)
            track_message(chat.id, msg.message_id)
            break
        except Exception as e:
            if attempt < 2:
                await asyncio.sleep(1.5 * (attempt + 1))
            else:
                logger.error("Failed to send welcome: %s", e)

    # ── Store as the last welcome so it gets deleted next time ──────────────
    if new_welcome_ids:
        last_welcomes[chat_key] = new_welcome_ids
        save_config(config)


async def callback_invite_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle INVITE-CHECK button press — show invite status as a popup alert."""
    query = update.callback_query

    data = query.data
    if not data.startswith("invite_check:"):
        await query.answer()
        return

    target_user_id = int(data.split(":")[1])
    tracking = config.get("invite_tracking", {})
    user_invites = tracking.get(str(target_user_id), 0)
    required = 1

    if user_invites >= required:
        status_text = (
            f"📋 Invite Status\n\n"
            f"Progress: {user_invites}/{required}\n\n"
            f"🖤 You have unlocked the group!\n"
            f"Enjoy the exclusive content."
        )
    else:
        remaining = required - user_invites
        status_text = (
            f"📋 Invite Status\n\n"
            f"Progress: {user_invites}/{required}\n\n"
            f"💋 It is detected that you have not unlocked the group.\n"
            f"You still need {remaining} invite(s) to gain access.\n\n"
            f"🖤 Keep going! Share your invite link."
        )

    await query.answer(text=status_text, show_alert=True)


async def grant_channel_access(user_id_str: str, context, source_chat):
    """Unban / add the user to every reward channel."""
    channel_ids = config.get("invite_channel_ids", [])
    if not channel_ids:
        return
    for cid in channel_ids:
        try:
            await context.bot.unban_chat_member(
                chat_id=cid,
                user_id=int(user_id_str),
                only_if_banned=True,
            )
            # Create a one-time invite link and notify the user
            link = await context.bot.create_chat_invite_link(
                chat_id=cid, member_limit=1
            )
            await context.bot.send_message(
                chat_id=int(user_id_str),
                text=(
                    f"🖤 You've met the invite goal!\n\n"
                    f"Here's your exclusive access link:\n{link.invite_link}"
                ),
            )
        except Exception as e:
            logger.error("Grant access error for %s in %s: %s", user_id_str, cid, e)


# ── Help, Admin & Test commands ──────────────────────────────────────────────

async def cmd_test(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show a test preview of the welcome message with progress bar."""
    user = update.effective_user
    test_invite_count = 0
    required = config.get("required_invites", 1)

    # Build a visual progress bar
    bar_length = 10
    filled_blocks = int((test_invite_count / required) * bar_length) if required > 0 else 0
    empty_blocks = bar_length - filled_blocks
    progress_bar = "🟩" * filled_blocks + "⬜" * empty_blocks
    required_suffix = "" if required == 1 else "s"

    # Use the actual bot username for preview
    bot_username = context.bot.username
    fake_link = f"https://t.me/{bot_username}?start=abc123"
    vip_link = "https://t.me/boost?c=3995632543"

    # Build share URL that opens Telegram's share/forward dialog
    share_text = f"Join Fast 🔥\n\n{fake_link}"
    share_url = f"tg://msg_url?url={fake_link}&text={share_text}"

    name = user.full_name
    username = f"@{user.username}" if user.username else name

    text = (
        f"<blockquote>Welcome {username}! Share 1 time to display group 🖤</blockquote>\n\n"
        f"Boost the telegram to gain VIP Exclusive content!"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📤 Share (0/1)",
                url=share_url
            ),
            InlineKeyboardButton(
                "👑 VIP ACCESS",
                url=vip_link
            ),
        ],
        [
            InlineKeyboardButton(
                "💬 Discord",
                url=DISCORD_LINK
            ),
            InlineKeyboardButton(
                "📋 INVITE-CHECK",
                callback_data=f"invite_check:{user.id}"
            ),
        ],
    ])

    await update.message.reply_text(
        "🧪 <b>Test Preview — Welcome Message</b>\n<i>(This is how it will look to new members)</i>\n",
        parse_mode="HTML",
    )
    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=keyboard,
    )


async def cmd_nuke(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Delete ALL messages in the chat — tracked and recent."""
    uid = update.effective_user.id
    if not is_admin(uid):
        await update.message.reply_text("⛔ You are not an admin.")
        return

    chat = update.effective_chat

    # Delete the user's /nuke command first
    try:
        await update.message.delete()
    except Exception:
        pass

    deleted = 0
    failed = 0

    # 1) Delete all tracked messages
    tracked = config.get("tracked_messages", {})
    chat_key = str(chat.id)
    tracked_ids = tracked.get(chat_key, [])

    if tracked_ids:
        batch_size = 100
        for i in range(0, len(tracked_ids), batch_size):
            batch = tracked_ids[i:i + batch_size]
            try:
                await context.bot.delete_messages(chat_id=chat.id, message_ids=batch)
                deleted += len(batch)
            except Exception:
                for mid in batch:
                    try:
                        await context.bot.delete_message(chat_id=chat.id, message_id=mid)
                        deleted += 1
                    except Exception:
                        failed += 1
        tracked[chat_key] = []
        save_config(config)

    # 2) Try to delete recent messages by iterating backwards from current msg ID
    # Telegram message IDs are sequential, so we can guess them
    current_id = update.message.message_id
    batch = []
    # Try going back up to 5000 messages (50 batches of 100)
    for msg_id in range(current_id - 1, max(current_id - 5001, 0), -1):
        batch.append(msg_id)
        if len(batch) == 100:
            try:
                await context.bot.delete_messages(chat_id=chat.id, message_ids=batch)
                deleted += len(batch)
            except Exception:
                for mid in batch:
                    try:
                        await context.bot.delete_message(chat_id=chat.id, message_id=mid)
                        deleted += 1
                    except Exception:
                        failed += 1
            batch = []
    # Delete remaining batch
    if batch:
        try:
            await context.bot.delete_messages(chat_id=chat.id, message_ids=batch)
            deleted += len(batch)
        except Exception:
            for mid in batch:
                try:
                    await context.bot.delete_message(chat_id=chat.id, message_id=mid)
                    deleted += 1
                except Exception:
                    failed += 1

    # Send a summary that auto-deletes after 5 seconds
    try:
        summary = await context.bot.send_message(
            chat_id=chat.id,
            text=f"💥 *Nuke complete!*\n\n"
                 f"✅ Deleted: {deleted} messages\n"
                 f"❌ Failed: {failed} messages",
            parse_mode="Markdown",
        )
        await asyncio.sleep(5)
        await summary.delete()
    except Exception:
        pass


async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show admin commands with full descriptions."""
    uid = update.effective_user.id
    if not is_admin(uid):
        await update.message.reply_text("⛔ You are not an admin.")
        return

    text = (
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🔧  *Admin Command Reference*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🤖  /start — Open the admin control panel\n\n"
        "📝  /setwelcome `<message>`\n"
        "    Set the welcome message sent to new members.\n"
        "    Placeholders: `{name}` `{username}` `{invite_link}`\n"
        "    `{invite_count}` `{required}` `{required_suffix}`\n"
        "    `{progress_bar}`\n\n"
        "📺  /addchannel `<channel_id>`\n"
        "    Add a reward channel that users unlock after\n"
        "    meeting the invite goal. The bot must be admin\n"
        "    in the channel. Get the ID from @userinfobot.\n\n"
        "❌  /removechannel `<channel_id>`\n"
        "    Remove a reward channel from the list.\n\n"
        "📋  /listchannels\n"
        "    Show all currently configured reward channels.\n\n"
        "🔢  /setinvites `<number>`\n"
        "    Set how many invites are required for access.\n"
        "    Example: `/setinvites 3` means users need 3 invites.\n\n"
        "👑  /addadmin `<user_id>`\n"
        "    Give another user admin access to the bot.\n"
        "    Get their user ID from @userinfobot.\n\n"
        "📊  /stats\n"
        "    View the invite leaderboard with all tracked users.\n\n"
        "🔄  /resetuser `<user_id>`\n"
        "    Reset a user's invite count to zero.\n\n"
        "🧹  /purge\n"
        "    Delete ALL messages the bot has sent in this chat.\n"
        "    Useful for clearing a channel or group quickly.\n\n"
        "🚫  /addtopic `<thread_id>`\n"
        "    Restrict a topic — messages there will\n"
        "    be auto-deleted.\n\n"
        "📋  /listtopics\n"
        "    Show all restricted topics.\n\n"
        "✅  /removetopic `<thread_id>`\n"
        "    Un-restrict a topic.\n\n"
        "🧹  /cleartopics\n"
        "    Remove all topic restrictions.\n\n"
        "🚫  /addword `<word>`\n"
        "    Add a word to the banned list.\n\n"
        "✅  /removeword `<word>`\n"
        "    Remove a word from the banned list.\n\n"
        "📋  /listwords\n"
        "    Show all banned words.\n\n"
        "🧪  /test\n"
        "    Preview the current welcome message and\n"
        "    progress bar layout.\n\n"
        "❓  /help — Full guide with setup instructions\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "⚙️  *Quick Setup*\n\n"
        "  1. Add bot to group as admin\n"
        "  2. Disable privacy mode via @BotFather\n"
        "  3. Add your ID with `/addadmin`\n"
        "  4. Add channels with `/addchannel`\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show detailed help with all commands, setup guide, and usage info."""
    uid = update.effective_user.id
    text = (
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🐱  *Kitty Unlocker — Bot Guide*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "👤 *USER COMMANDS*\n\n"
        "  /start — Check if the bot is online\n"
        "  /help — Show this help message\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "📖 *HOW IT WORKS*\n\n"
        "1️⃣  When you join the group, the bot sends you a\n"
        "    welcome message with your *personal invite link*.\n\n"
        "2️⃣  Share that link with friends and have them join\n"
        "    the group through it.\n\n"
        "3️⃣  Once you've invited the required number of people,\n"
        "    you'll *automatically* gain access to all the\n"
        "    exclusive reward channels! 🎉\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
    )
    if is_admin(uid):
        text += (
            "\n🔧 *ADMIN COMMANDS*\n\n"
            "  /start — Open the admin control panel\n\n"
            "  /setwelcome `<message>`\n"
            "    Customize the welcome message sent to new members.\n"
            "    Use placeholders like `{name}`, `{invite_link}`,\n"
            "    `{progress_bar}` to personalize it.\n\n"
            "  /addchannel `<channel_id>`\n"
            "    Add a reward channel. Users who complete the\n"
            "    invite goal will get access to this channel.\n"
            "    (Get channel ID by forwarding a message to\n"
            "    @userinfobot on Telegram.)\n\n"
            "  /removechannel `<channel_id>`\n"
            "    Remove a reward channel from the list.\n\n"
            "  /listchannels\n"
            "    View all currently configured reward channels.\n\n"
            "  /setinvites `<number>`\n"
            "    Set how many invites a user needs to gain access.\n"
            "    Default is 1. Example: `/setinvites 3`\n\n"
            "  /addadmin `<user_id>`\n"
            "    Grant admin access to another user so they can\n"
            "    manage the bot too. (Get user ID from @userinfobot)\n\n"
            "  /stats\n"
            "    View the invite leaderboard — see who has invited\n"
            "    how many people and who has earned access.\n\n"
            "  /resetuser `<user_id>`\n"
            "    Reset a specific user's invite count back to zero.\n\n"
            "  /purge\n"
            "    Wipe all messages the bot has sent in this chat.\n"
            "    Sends a batch delete, then auto-clears summary.\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "📝 *WELCOME MESSAGE PLACEHOLDERS*\n\n"
            "  `{name}` — The user's full name\n"
            "  `{username}` — @username (or name if none)\n"
            "  `{invite_link}` — Their personal invite link\n"
            "  `{invite_count}` — How many people they've invited\n"
            "  `{required}` — Number of invites needed\n"
            "  `{required_suffix}` — Adds \"s\" when required > 1\n"
            "  `{progress_bar}` — Visual progress bar 🟩⬜\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "⚙️ *SETUP CHECKLIST*\n\n"
            "  ✅ Bot token configured in `config.json`\n"
            "  ☐  Add your user ID to `admin_ids` in config\n"
            "  ☐  Add the bot to your group as an *admin*\n"
            "  ☐  Permissions needed: Delete messages,\n"
            "      Invite users via link, Manage chat\n"
            "  ☐  Disable privacy mode in @BotFather\n"
            "      (/setprivacy → select bot → Disable)\n"
            "  ☐  Add reward channels with `/addchannel`\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not is_admin(uid):
        await update.message.reply_text("👋 Bot is running!")
        return

    text = (
        "🤖 *Bot Admin Panel*\n\n"
        "*/setwelcome* `<message>` — Set the welcome message\n"
        "  Placeholders:\n"
        "  `{name}` `{username}` `{invite_link}`\n"
        "  `{invite_count}` `{required}` `{required_suffix}` `{progress_bar}`\n\n"
        "*/addchannel* `<channel_id>` — Add a reward channel\n"
        "*/removechannel* `<channel_id>` — Remove a reward channel\n"
        "*/listchannels* — Show reward channels\n\n"
        "*/setinvites* `<number>` — Invites needed for access (default 1)\n"
        "*/addadmin* `<user_id>` — Add another admin\n"
        "*/stats* — Show invite stats\n"
        "*/resetuser* `<user_id>` — Reset a user's invite count\n"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_setwelcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text(
            "Usage: `/setwelcome <message>`\n"
            "Placeholders: `{name}` `{username}` `{invite_link}`\n"
            "`{invite_count}` `{required}` `{required_suffix}` `{progress_bar}`",
            parse_mode="Markdown",
        )
        return
    config["welcome_message"] = " ".join(context.args)
    save_config(config)
    await update.message.reply_text("✅ Welcome message updated!")


async def cmd_addchannel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("Usage: `/addchannel <channel_id>`", parse_mode="Markdown")
        return
    cid = context.args[0]
    channels = config.setdefault("invite_channel_ids", [])
    if cid not in channels:
        channels.append(cid)
        save_config(config)
        await update.message.reply_text(f"✅ Channel `{cid}` added.", parse_mode="Markdown")
    else:
        await update.message.reply_text("Channel already in list.")


async def cmd_removechannel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("Usage: `/removechannel <channel_id>`", parse_mode="Markdown")
        return
    cid = context.args[0]
    channels = config.get("invite_channel_ids", [])
    if cid in channels:
        channels.remove(cid)
        save_config(config)
        await update.message.reply_text(f"✅ Channel `{cid}` removed.", parse_mode="Markdown")
    else:
        await update.message.reply_text("Channel not found.")


async def cmd_listchannels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    channels = config.get("invite_channel_ids", [])
    if channels:
        lines = "\n".join(f"• `{c}`" for c in channels)
        await update.message.reply_text(f"*Reward channels:*\n{lines}", parse_mode="Markdown")
    else:
        await update.message.reply_text("No reward channels configured yet.")


async def cmd_setinvites(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: `/setinvites <number>`", parse_mode="Markdown")
        return
    config["required_invites"] = int(context.args[0])
    save_config(config)
    await update.message.reply_text(f"✅ Required invites set to {config['required_invites']}.")


async def cmd_addadmin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: `/addadmin <user_id>`", parse_mode="Markdown")
        return
    uid = int(context.args[0])
    admins = config.setdefault("admin_ids", [])
    if uid not in admins:
        admins.append(uid)
        save_config(config)
        await update.message.reply_text(f"✅ User `{uid}` added as admin.", parse_mode="Markdown")
    else:
        await update.message.reply_text("Already an admin.")


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    tracking = config.get("invite_tracking", {})
    required = config.get("required_invites", 1)
    if not tracking:
        await update.message.reply_text("No invite data yet.")
        return
    lines = []
    for uid, count in sorted(tracking.items(), key=lambda x: -x[1]):
        status = "✅" if count >= required else "⏳"
        lines.append(f"{status} `{uid}` — {count} invite(s)")
    text = "*Invite stats:*\n" + "\n".join(lines)
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_resetuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("Usage: `/resetuser <user_id>`", parse_mode="Markdown")
        return
    uid = context.args[0]
    tracking = config.get("invite_tracking", {})
    if uid in tracking:
        del tracking[uid]
        save_config(config)
        await update.message.reply_text(f"✅ Reset invite count for `{uid}`.", parse_mode="Markdown")
    else:
        await update.message.reply_text("User not found in tracking.")


# ── Topic Restriction ────────────────────────────────────────────────────────

async def cmd_addtopic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add a topic to the restricted list. Messages there will be auto-deleted."""
    uid = update.effective_user.id
    if not is_admin(uid):
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text(
            "Usage: `/addtopic <topic_thread_id>`\n\n"
            "Add a topic to the restricted list. Messages in restricted topics will be auto-deleted.\n\n"
            "To find the topic ID, forward a message from the topic to @userinfobot",
            parse_mode="Markdown",
        )
        return
    topic_id = int(context.args[0])
    restricted = config.setdefault("restricted_topics", [])
    if topic_id not in restricted:
        restricted.append(topic_id)
        save_config(config)
        await update.message.reply_text(
            f"✅ Topic `{topic_id}` added to restricted list.\n"
            f"Messages in this topic will be auto-deleted.",
            parse_mode="Markdown",
        )
    else:
        await update.message.reply_text(f"Topic `{topic_id}` is already restricted.", parse_mode="Markdown")


async def cmd_listtopics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show all restricted topics."""
    uid = update.effective_user.id
    if not is_admin(uid):
        return
    restricted = config.get("restricted_topics", [])
    if restricted:
        lines = "\n".join(f"• `{t}`" for t in restricted)
        await update.message.reply_text(
            f"🚫 *Restricted Topics:*\n{lines}\n\n"
            f"Messages in these topics will be auto-deleted.",
            parse_mode="Markdown",
        )
    else:
        await update.message.reply_text(
            "📋 No restricted topics.\n\n"
            "Use `/addtopic <id>` to restrict a topic.",
            parse_mode="Markdown",
        )


async def cmd_removetopic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Remove a topic from the restricted list."""
    uid = update.effective_user.id
    if not is_admin(uid):
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: `/removetopic <topic_thread_id>`", parse_mode="Markdown")
        return
    topic_id = int(context.args[0])
    restricted = config.get("restricted_topics", [])
    if topic_id in restricted:
        restricted.remove(topic_id)
        save_config(config)
        await update.message.reply_text(f"✅ Topic `{topic_id}` removed from restricted list.", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"Topic `{topic_id}` is not in the restricted list.", parse_mode="Markdown")


async def cmd_cleartopics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Remove all topic restrictions."""
    uid = update.effective_user.id
    if not is_admin(uid):
        return
    config["restricted_topics"] = []
    save_config(config)
    await update.message.reply_text("✅ All topic restrictions removed. Users can now send messages in any topic.")


async def enforce_topic_restriction(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Delete messages sent in restricted topics."""
    if not update.message:
        return

    # Get restricted topics list
    restricted = config.get("restricted_topics", [])
    if not restricted:
        return

    # Skip admin messages
    if is_admin(update.effective_user.id):
        return

    # Skip messages in private chats (no topic concept)
    if update.effective_chat.type == "private":
        return

    # Check if message is in a topic (forum groups have message_thread_id)
    thread_id = getattr(update.message, "message_thread_id", None)
    if not thread_id:
        return

    # If the message IS in a restricted topic, delete it
    if thread_id in restricted:
        try:
            await update.message.delete()
        except Exception:
            pass


# ── Banned Words Filter ──────────────────────────────────────────────────────

async def enforce_banned_words(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Delete messages containing banned words."""
    if not update.message:
        return

    # Skip admin messages
    if is_admin(update.effective_user.id):
        return

    # Skip private chats
    if update.effective_chat.type == "private":
        return

    text = update.message.text or update.message.caption or ""
    if not text:
        return

    banned = config.get("banned_words", [])
    text_lower = text.lower()

    for word in banned:
        if word.lower() in text_lower:
            try:
                await update.message.delete()
            except Exception:
                pass
            return


async def cmd_addword(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add a word to the banned words list."""
    uid = update.effective_user.id
    if not is_admin(uid):
        return
    if not context.args:
        await update.message.reply_text("Usage: `/addword <word>`", parse_mode="Markdown")
        return
    word = context.args[0].lower()
    banned = config.setdefault("banned_words", [])
    if word not in banned:
        banned.append(word)
        save_config(config)
        await update.message.reply_text(f"✅ Word `{word}` added to banned list.", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"Word `{word}` is already banned.", parse_mode="Markdown")


async def cmd_removeword(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Remove a word from the banned words list."""
    uid = update.effective_user.id
    if not is_admin(uid):
        return
    if not context.args:
        await update.message.reply_text("Usage: `/removeword <word>`", parse_mode="Markdown")
        return
    word = context.args[0].lower()
    banned = config.get("banned_words", [])
    if word in banned:
        banned.remove(word)
        save_config(config)
        await update.message.reply_text(f"✅ Word `{word}` removed from banned list.", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"Word `{word}` is not in the banned list.", parse_mode="Markdown")


async def cmd_listwords(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show all banned words."""
    uid = update.effective_user.id
    if not is_admin(uid):
        return
    banned = config.get("banned_words", [])
    if banned:
        lines = "• " + "\n• ".join(f"`{w}`" for w in banned)
        await update.message.reply_text(
            f"🚫 *Banned Words ({len(banned)}):*\n{lines}",
            parse_mode="Markdown",
        )
    else:
        await update.message.reply_text("No banned words configured.")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    token = os.environ.get("BOT_TOKEN") or config.get("bot_token", "")
    if not token:
        raise ValueError(
            "No bot token found! Either:\n"
            "  1. Set the BOT_TOKEN environment variable, or\n"
            "  2. Add \"bot_token\": \"YOUR_TOKEN\" to config.json"
        )

    app = Application.builder().token(token).build()

    # Delete join/leave service messages
    app.add_handler(MessageHandler(
        filters.StatusUpdate.NEW_CHAT_MEMBERS | filters.StatusUpdate.LEFT_CHAT_MEMBER,
        delete_system_message
    ))

    # Track new members via ChatMember updates (needed for invite link tracking)
    app.add_handler(ChatMemberHandler(track_new_member, ChatMemberHandler.CHAT_MEMBER))

    # Help & utility
    app.add_handler(CommandHandler("help",          cmd_help))
    app.add_handler(CommandHandler("admin",         cmd_admin))
    app.add_handler(CommandHandler("test",          cmd_test))
    app.add_handler(CommandHandler("nuke",          cmd_nuke))

    # Callback handlers
    app.add_handler(CallbackQueryHandler(callback_invite_check, pattern=r"^invite_check:"))

    # Admin commands
    app.add_handler(CommandHandler("start",         cmd_start))
    app.add_handler(CommandHandler("setwelcome",    cmd_setwelcome))
    app.add_handler(CommandHandler("addchannel",    cmd_addchannel))
    app.add_handler(CommandHandler("removechannel", cmd_removechannel))
    app.add_handler(CommandHandler("listchannels",  cmd_listchannels))
    app.add_handler(CommandHandler("setinvites",    cmd_setinvites))
    app.add_handler(CommandHandler("addadmin",      cmd_addadmin))
    app.add_handler(CommandHandler("stats",         cmd_stats))
    app.add_handler(CommandHandler("resetuser",     cmd_resetuser))

    # Topic restriction commands
    app.add_handler(CommandHandler("addtopic",      cmd_addtopic))
    app.add_handler(CommandHandler("listtopics",    cmd_listtopics))
    app.add_handler(CommandHandler("removetopic",   cmd_removetopic))
    app.add_handler(CommandHandler("cleartopics",   cmd_cleartopics))

    # Banned words management commands
    app.add_handler(CommandHandler("addword",      cmd_addword))
    app.add_handler(CommandHandler("removeword",   cmd_removeword))
    app.add_handler(CommandHandler("listwords",    cmd_listwords))

    # Enforce topic restriction on all non-command messages
    app.add_handler(MessageHandler(
        filters.ALL & ~filters.COMMAND & ~filters.StatusUpdate.ALL,
        enforce_topic_restriction
    ))

    # Enforce banned words filter on all non-command messages
    app.add_handler(MessageHandler(
        filters.ALL & ~filters.COMMAND & ~filters.StatusUpdate.ALL,
        enforce_banned_words
    ))

    # Auto-post random "accepted" messages every 20-30 seconds
    if app.job_queue:
        app.job_queue.run_repeating(
            auto_post_message,
            interval=25,  # 25 seconds (middle of 20-30 range)
            first=10,     # First post after 10 seconds
        )

        # Auto-post random GIFs every 60 seconds (Telegram rate limit for animations)
        app.job_queue.run_repeating(
            auto_post_gif,
            interval=60,
            first=5,      # First GIF after 5 seconds
        )

    logger.info("Bot started.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
