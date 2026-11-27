import asyncio
import logging
import threading
import os
from flask import Flask
from mcpycore import MinecraftClient, PROTOCOL_LATEST
from mcpycore.client.reconnect import ExponentialBackoff

# --- إعداد السجلات ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- إعدادات السيرفر ---
SERVER_HOST = "nxusworld.mcsh.gg"
SERVER_PORT = 25565
BOT_USERNAME = "RenderBot"
PROTOCOL_VERSION = PROTOCOL_LATEST  # جرّب 767 لـ 1.21.1، 765 لـ 1.20.4 إذا فشل

# --- خدمة الويب (لإبقاء Render نشطاً) ---
app = Flask(__name__)

@app.route("/")
def health():
    return "Bot is running", 200

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

# --- منطق البوت ---
async def bot_logic():
    logger.info(f"محاولة الاتصال بـ {SERVER_HOST}:{SERVER_PORT} كـ {BOT_USERNAME}...")
    
    client = MinecraftClient(
        host=SERVER_HOST,
        port=SERVER_PORT,
        username=BOT_USERNAME,
        protocol_version=PROTOCOL_VERSION,
        reconnect_policy=ExponentialBackoff(
            base_delay=5.0,
            max_delay=120.0,
            max_attempts=20
        )
    )

    @client.event
    async def on_connect(c):
        logger.info(f"✅ تم الاتصال بنجاح! الموضع: {c.position}")

    @client.event
    async def on_spawn(x, y, z):
        logger.info(f"📍 ظهر البوت في ({x:.1f}, {y:.1f}, {z:.1f})")

    @client.event
    async def on_chat(message, sender):
        logger.info(f"[دردشة] {sender}: {message}")

    @client.event
    async def on_disconnect(reason):
        logger.warning(f"❌ تم قطع الاتصال: {reason}")

    @client.event
    async def on_error(exc):
        logger.error(f"⚠️ خطأ: {exc}")

    try:
        await client.start()
    except Exception as e:
        logger.critical(f"فشل الاتصال: {e}")

def run_bot():
    """تشغيل حلقة asyncio في thread منفصل"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(bot_logic())
    except Exception as e:
        logger.critical(f"خطأ في حلقة البوت: {e}")

# --- نقطة الدخول ---
if __name__ == "__main__":
    # تشغيل البوت في الخلفية
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()
    logger.info("تم بدء thread البوت، الآن تشغيل خدمة الويب...")
    
    # تشغيل خدمة الويب في الـ thread الرئيسي (مطلوب لـ Render)
    run_web()
