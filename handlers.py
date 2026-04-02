"""
Command handlers for the Telegram bot.
Contains all user and admin command logic.
"""

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from telegram.error import TelegramError
import database
from config import (
    ADMIN_IDS, 
    REMOVE_ON_DONE,
    INVALID_REQUEST_MESSAGE,
    DUPLICATE_REQUEST_MESSAGE,
    NO_NAME_PROVIDED_MESSAGE,
    WRONG_DONE_FORMAT_MESSAGE,
    NOT_FOUND_MESSAGE
)


# ============== HELPER FUNCTIONS ==============

def is_admin(user_id: int) -> bool:
    """Check if user is an admin."""
    return user_id in ADMIN_IDS


def get_status_emoji(status: str) -> str:
    """Get emoji for request status."""
    return "✅" if status == "done" else "⏳"


async def build_pinned_message() -> str:
    """Build the formatted pinned message with all requests."""
    requests = await database.get_all_requests()
    
    if not requests:
        return "📋 REQUEST LIST\n\n🎬 Movies & Anime:\nNo pending requests."
    
    message = "📋 REQUEST LIST\n\n🎬 Movies & Anime:\n"
    
    for idx, req in enumerate(requests, 1):
        name = req["name"]
        requester = req["requested_by_name"] if req["requested_by_name"] else "[anonymous]"
        status = req["status"]
        
        if status == "done" and not REMOVE_ON_DONE:
            message += f"{idx}. {name} — {requester} ✅\n"
        elif status == "pending":
            message += f"{idx}. {name} — {requester}\n"
    
    return message


async def update_all_pinned_messages(context: ContextTypes.DEFAULT_TYPE):
    """Update pinned messages in all registered target groups/channels."""
    targets = await database.get_all_targets()
    message_text = await build_pinned_message()
    
    for target in targets:
        chat_id = int(target["chat_id"])
        pinned_message_id = target.get("pinned_message_id")
        
        try:
            if pinned_message_id:
                # Edit existing pinned message
                await context.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=int(pinned_message_id),
                    text=message_text
                )
            else:
                # Create new pinned message
                sent_message = await context.bot.send_message(
                    chat_id=chat_id,
                    text=message_text
                )
                await context.bot.pin_chat_message(
                    chat_id=chat_id,
                    message_id=sent_message.message_id
                )
                await database.update_target_pinned_message(chat_id, sent_message.message_id)
        except TelegramError as e:
            print(f"Error updating pinned message in {chat_id}: {e}")


# ============== USER COMMANDS ==============

async def handle_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /request command - works in both group and PM."""
    user = update.effective_user
    chat = update.effective_chat
    
    # Extract request name from command
    if not context.args:
        await update.message.reply_text(NO_NAME_PROVIDED_MESSAGE)
        return
    
    name = " ".join(context.args).strip()
    
    if not name:
        await update.message.reply_text(NO_NAME_PROVIDED_MESSAGE)
        return
    
    # Check for duplicates
    existing_status = await database.check_duplicate(name)
    if existing_status:
        status_text = "Pending ⏳" if existing_status == "pending" else "Done ✅"
        await update.message.reply_text(
            DUPLICATE_REQUEST_MESSAGE.format(name=name, status=status_text)
        )
        return
    
    # Determine source and user name
    source = "pm" if chat.type == "private" else "group"
    user_name = None if source == "pm" else f"{user.first_name}{' ' + user.last_name if user.last_name else ''}"
    
    # Add to database
    success = await database.add_request(name, user.id, user_name, source)
    
    if success:
        await update.message.reply_text(f"✅ Request added: {name}")
        await update_all_pinned_messages(context)
    else:
        await update.message.reply_text("❌ Failed to add request. Please try again.")


async def handle_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /list command - show all requests."""
    requests = await database.get_all_requests()
    
    if not requests:
        await update.message.reply_text("📋 No pending requests.")
        return
    
    message = "📋 REQUEST LIST\n\n"
    for idx, req in enumerate(requests, 1):
        name = req["name"]
        requester = req["requested_by_name"] if req["requested_by_name"] else "[anonymous]"
        message += f"{idx}. {name} — {requester}\n"
    
    await update.message.reply_text(message)


async def handle_myrequest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /myrequest command - show user's own requests."""
    user = update.effective_user
    requests = await database.get_user_requests(user.id)
    
    if not requests:
        await update.message.reply_text("📋 You haven't made any requests yet.")
        return
    
    message = "📋 YOUR REQUESTS\n\n"
    for idx, req in enumerate(requests, 1):
        name = req["name"]
        status = "Done ✅" if req["status"] == "done" else "Pending ⏳"
        message += f"{idx}. {name} — {status}\n"
    
    await update.message.reply_text(message)


# ============== ADMIN COMMANDS ==============

async def handle_done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /done command - mark request as fulfilled (admin only, PM only)."""
    user = update.effective_user
    chat = update.effective_chat
    
    # Check if admin
    if not is_admin(user.id):
        return
    
    # Check if in PM
    if chat.type != "private":
        return
    
    # Parse command: /done Name | Link
    if not context.args or "|" not in " ".join(context.args):
        await update.message.reply_text(WRONG_DONE_FORMAT_MESSAGE)
        return
    
    full_text = " ".join(context.args)
    parts = full_text.split("|", 1)
    
    if len(parts) != 2:
        await update.message.reply_text(WRONG_DONE_FORMAT_MESSAGE)
        return
    
    name = parts[0].strip()
    link = parts[1].strip()
    
    if not name or not link:
        await update.message.reply_text(WRONG_DONE_FORMAT_MESSAGE)
        return
    
    # Mark as done in database
    request = await database.mark_request_done(name)
    
    if not request:
        await update.message.reply_text(NOT_FOUND_MESSAGE.format(name=name))
        return
    
    # Send release post to all target groups
    release_message = f"""✅ REQUEST FULFILLED!

🎬 {name}
🔗 {link}

This title was requested by the community."""
    
    targets = await database.get_all_targets()
    for target in targets:
        try:
            await context.bot.send_message(
                chat_id=int(target["chat_id"]),
                text=release_message
            )
        except TelegramError as e:
            print(f"Error sending release message to {target['chat_id']}: {e}")
    
    # If request was from PM, notify the user
    if request["source"] == "pm":
        try:
            notification = f"""🎉 Your requested "{name}" is now available!
🔗 {link}"""
            await context.bot.send_message(
                chat_id=int(request["requested_by_id"]),
                text=notification
            )
        except TelegramError as e:
            print(f"Error notifying user {request['requested_by_id']}: {e}")
    
    # Update pinned messages
    await update_all_pinned_messages(context)
    
    await update.message.reply_text(f"✅ Marked '{name}' as done and notified users.")


async def handle_remove(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /remove command - remove request (admin only, PM only)."""
    user = update.effective_user
    chat = update.effective_chat
    
    # Check if admin
    if not is_admin(user.id):
        return
    
    # Check if in PM
    if chat.type != "private":
        return
    
    # Parse command
    if not context.args:
        await update.message.reply_text("❌ Please provide a name. Example: /remove Interstellar")
        return
    
    name = " ".join(context.args).strip()
    
    # Remove from database
    success = await database.remove_request(name)
    
    if not success:
        await update.message.reply_text(NOT_FOUND_MESSAGE.format(name=name))
        return
    
    # Update pinned messages
    await update_all_pinned_messages(context)
    
    await update.message.reply_text(f"✅ Removed '{name}' from the request list.")


async def handle_addgroup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /addgroup command - add a target group/channel (admin only, PM only)."""
    user = update.effective_user
    chat = update.effective_chat
    
    # Check if admin and in PM
    if not is_admin(user.id) or chat.type != "private":
        return
    
    await update.message.reply_text(
        "Please forward a message from the group/channel you want to add, or reply to this message with the chat ID."
    )


async def handle_removegroup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /removegroup command - remove a target group/channel (admin only, PM only)."""
    user = update.effective_user
    chat = update.effective_chat
    
    # Check if admin and in PM
    if not is_admin(user.id) or chat.type != "private":
        return
    
    if not context.args:
        await update.message.reply_text("❌ Please provide a chat ID. Example: /removegroup -1001234567890")
        return
    
    try:
        chat_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ Invalid chat ID format.")
        return
    
    success = await database.remove_target(chat_id)
    
    if success:
        await update.message.reply_text(f"✅ Removed target group/channel: {chat_id}")
    else:
        await update.message.reply_text(f"⚠️ Target {chat_id} not found.")


async def handle_listgroups(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /listgroups command - list all target groups/channels (admin only, PM only)."""
    user = update.effective_user
    chat = update.effective_chat
    
    # Check if admin and in PM
    if not is_admin(user.id) or chat.type != "private":
        return
    
    targets = await database.get_all_targets()
    
    if not targets:
        await update.message.reply_text("📋 No target groups/channels registered.")
        return
    
    message = "📋 REGISTERED TARGETS\n\n"
    for idx, target in enumerate(targets, 1):
        title = target.get("title", "Unknown")
        chat_id = target["chat_id"]
        message += f"{idx}. {title} ({chat_id})\n"
    
    await update.message.reply_text(message)


async def handle_forwarded_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle forwarded messages for adding groups (admin only, PM only)."""
    user = update.effective_user
    chat = update.effective_chat
    
    # Check if admin and in PM
    if not is_admin(user.id) or chat.type != "private":
        return
    
    # Check if message is forwarded from a channel or has forward info
    if update.message.forward_from_chat:
        forward_chat = update.message.forward_from_chat
        chat_id = forward_chat.id
        title = forward_chat.title or "Unknown"
        
        success = await database.add_target(chat_id, title)
        
        if success:
            await update.message.reply_text(f"✅ Added target: {title} ({chat_id})")
        else:
            await update.message.reply_text(f"⚠️ Target {title} ({chat_id}) already exists.")


async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle any text message that doesn't match a command."""
    chat = update.effective_chat
    text = update.message.text
    
    # Only respond to wrong commands in PM
    if chat.type == "private":
        # Check if it looks like a command attempt (starts with / or \)
        if text and (text.startswith("/") or text.startswith("\\")):
            await update.message.reply_text(INVALID_REQUEST_MESSAGE)
        # Also handle plain text that might be a request attempt
        elif text and not text.startswith("/"):
            await update.message.reply_text(INVALID_REQUEST_MESSAGE)