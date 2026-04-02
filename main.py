"""
Main entry point for the Telegram Request Bot.
Sets up handlers and starts the bot.
"""

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters
)
from config import BOT_TOKEN
import handlers


def main():
    """Start the bot."""
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # User commands (work in both group and PM)
    application.add_handler(CommandHandler("request", handlers.handle_request))
    application.add_handler(CommandHandler("list", handlers.handle_list))
    application.add_handler(CommandHandler("myrequest", handlers.handle_myrequest))
    
    # Admin commands (PM only)
    application.add_handler(CommandHandler("done", handlers.handle_done))
    application.add_handler(CommandHandler("remove", handlers.handle_remove))
    application.add_handler(CommandHandler("addgroup", handlers.handle_addgroup))
    application.add_handler(CommandHandler("removegroup", handlers.handle_removegroup))
    application.add_handler(CommandHandler("listgroups", handlers.handle_listgroups))
    
    # Handle forwarded messages for adding groups
    application.add_handler(
        MessageHandler(
            filters.FORWARDED & filters.ChatType.PRIVATE,
            handlers.handle_forwarded_message
        )
    )
    
    # Handle invalid commands and plain text in PM
    application.add_handler(
        MessageHandler(
            filters.TEXT & filters.ChatType.PRIVATE & ~filters.COMMAND,
            handlers.handle_text_message
        )
    )
    
    # Start the bot
    print("🤖 Bot started successfully!")
    application.run_polling(allowed_updates=["message"])


if __name__ == "__main__":
    main()