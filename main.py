import asyncio
import logging
import os
from pyrogram import Client, filters
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# ====================================================================
# 1. CONFIGURATION: YOUR FINAL STABLE LOGIN STRING
# ====================================================================

# 🚨 Your entire space-free string is pasted below. 
# This is loaded directly into memory and is the key to stability.
SESSION_STRING = "BQG2HJkAlfc_ICQywoLEWg0STWxygBzVw_Y6DoNk8PQTaHubd-fWkN8GvnDTL1Hpfutqn6rh2Gk9709E7NnBNAb-rMxQzJoE8A8rgQVTdQ_OnlE3JyPT-2Qk6vYaDERFD6q0f_9U2lrYxXFgUHRlteeJekLR4uCz4h6HtMCDm4N4zlQe218ASmn9GCNX0e_QuOEXRTxz01UAVqZMZj6WdHdFg8F4rhrkcqG9T_9i-3WoH9ogxoVvwD7cyCkR2tV9ATMHQN53SRZx_igIDyKkN8x1eOIRP8-18mYb3caQvIQf90ezTEj_l4yK61JqrUbNW2IwZMt6w_J3RdbDv_3eRCYoby3dgAAAAF_AXn1AA" 

# Your fixed User ID and Bot Target
USER_ID_TO_LISTEN = 6425770485
BOT_B_TARGET = "@InstaViewsRobot"

# ====================================================================
# 2. INITIALIZATION & GLOBAL STATE
# ====================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
log = logging.getLogger('main_bot')
log.setLevel(logging.INFO)

saved_message_text = "No message saved yet. Reply to a message with /save to set one."
scheduled_job = None
scheduler = AsyncIOScheduler()

# Initialize the Pyrogram Client using the string session
app = Client(SESSION_STRING)

# ====================================================================
# 3. SCHEDULER FUNCTION
# ====================================================================

async def send_scheduled_message():
    """Sends the saved message to the target bot (Bot B) from your account."""
    global saved_message_text
    
    if saved_message_text and "No message saved" not in saved_message_text:
        log.info(f"Sending scheduled message to {BOT_B_TARGET}...")
        try:
            await app.send_message(
                chat_id=BOT_B_TARGET, 
                text=saved_message_text
            )
            log.info("Message successfully sent.")
        except Exception as e:
            # If the script fails here, the scheduler will log the error and try again in 5 minutes.
            log.error(f"Failed to send message to {BOT_B_TARGET}: {e}")

# ====================================================================
# 4. MESSAGE HANDLERS
# ====================================================================

@app.on_message(filters.command("save") & filters.private & filters.user(USER_ID_TO_LISTEN))
async def save_and_schedule_command(client, message):
    """Saves the message text and starts the 5-minute scheduler."""
    global saved_message_text, scheduled_job

    if not message.reply_to_message or not message.reply_to_message.text:
        await message.reply("❌ **Reply to the message** you want to save and send every 5 minutes with the `/save` command.")
        return

    # 1. Save the new message text
    saved_message_text = message.reply_to_message.text
    
    # 2. Stop any existing job
    if scheduled_job:
        scheduled_job.remove()
        log.info("Previous job stopped.")
    
    # 3. Schedule the new job to run every 5 minutes
    scheduled_job = scheduler.add_job(
        send_scheduled_message, 
        'interval', 
        minutes=5, 
        id='periodic_forward'
    )
    
    response_text = (
        f"✅ **New message saved and scheduled!**\n\n"
        f"**Message:** `{saved_message_text[:80]}...`\n"
        f"**Target:** `{BOT_B_TARGET}`\n"
        f"**Interval:** Every 5 minutes.\n"
        f"Use `/stop` to halt the scheduler."
    )
    await message.reply(response_text)
    log.info("New message saved and scheduler started.")


@app.on_message(filters.command("stop") & filters.private & filters.user(USER_ID_TO_LISTEN))
async def stop_scheduler_command(client, message):
    """Stops the recurring scheduling job."""
    global scheduled_job
    
    if scheduled_job:
        scheduled_job.remove()
        scheduled_job = None
        await message.reply("🛑 **Scheduler stopped.** The message will no longer be sent to Bot B.")
        log.info("Scheduler stopped by user command.")
    else:
        await message.reply("The scheduler is currently not running.")

# ====================================================================
# 5. MAIN EXECUTION
# ====================================================================

async def main():
    """Starts the scheduler and the Pyrogram client."""
    log.info("Starting User Bot Client and connecting to Telegram...")
    await app.start()
    
    scheduler.start()
    log.info("Scheduler has started. Awaiting /save command.")
    
    await asyncio.Future()

if __name__ == "__main__":
    # NOTE: The keep_alive() function has been removed entirely, 
    # as this code is now intended for a stable worker host.
    try:
        app.run(main())
    except KeyboardInterrupt:
        log.warning("User interrupted. Shutting down gracefully...")
        if scheduler.running:
            scheduler.shutdown()
        asyncio.get_event_loop().run_until_complete(app.stop())
    except Exception as e:
        log.error(f"An unexpected error occurred: {e}")
