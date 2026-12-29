import os
import logging
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters
)
from openai import OpenAI

load_dotenv()
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("football-bot")

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_IDS = {
    int(x.strip()) for x in os.getenv("ADMIN_USER_IDS", "").split(",")
    if x.strip().isdigit()
}
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
ALLOW_NO_AI = os.getenv("ALLOW_NO_AI", "1") == "1"

MENU = [
    ["🧠 دستیار هوشمند فوتبال", "📋 آنالیز تاکتیکی"],
    ["🏃 آنالیز بدنی", "🎯 طراحی تمرین"],
    ["📊 گزارش بازیکن", "⚽ اطلاعات مسابقات"],
    ["ℹ️ راهنما", "👤 پنل مدیر"],
]

SYSTEM_PROMPT = """تو یک دستیار تخصصی فوتبال به زبان فارسی هستی.
برای مربیان، آنالیزورها، بازیکنان و هواداران پاسخ دقیق، کاربردی و ساختارمند بده.
در آنالیز تاکتیکی به فرم بازی، ساختار دفاعی و هجومی، پرس، انتقال‌ها، فاصله خطوط،
نقش پست‌ها و نقاط قوت و ضعف توجه کن.
در آنالیز بدنی مفاهیم Sprint، HSR، شتاب، کاهش سرعت، RPE، Wellness و بار تمرینی
را با تعریف و کاربرد درست توضیح بده. در طراحی تمرین، هدف، سازماندهی، زمان،
شدت، تعداد تکرار، استراحت، فضای تمرین و نکات مربیگری را مشخص کن.
هرگز آمار زنده، نتیجه مسابقه یا داده بازیکن را جعل نکن. اگر داده‌ای در اختیار
نداری، صریح بگو و اطلاعات لازم را درخواست کن. تشخیص پزشکی نده."""

client = OpenAI(api_key=API_KEY) if API_KEY else None

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    role = "مدیر" if is_admin(user.id) else "کاربر"
    await update.message.reply_text(
        f"سلام {user.first_name or 'دوست فوتبال'}! ⚽\n"
        f"به دستیار جامع فوتبال خوش آمدی.\nنقش شما: {role}\n\n"
        "از منو انتخاب کن یا سؤال فوتبالی‌ات را مستقیم بنویس.",
        reply_markup=ReplyKeyboardMarkup(MENU, resize_keyboard=True)
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "قابلیت‌ها:\n"
        "• آنالیز تاکتیکی و ساختار دفاعی/هجومی\n"
        "• شاخص‌های آمادگی جسمانی و بار تمرین\n"
        "• طراحی جلسه تمرینی و تمرینات اختصاصی\n"
        "• گزارش عملکرد بازیکن\n"
        "• پرسش و پاسخ تخصصی فوتبال\n\n"
        "برای تحلیل دقیق‌تر، نام تیم/بازیکن، فصل، مسابقه یا داده‌های موردنظر را بفرست."
    )

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ این بخش فقط برای مدیر ربات فعال است.")
        return
    await update.message.reply_text(
        "👤 پنل مدیر\n"
        f"شناسه شما: {update.effective_user.id}\n"
        f"اتصال هوش مصنوعی: {'فعال' if client else 'غیرفعال'}\n"
        f"مدل تنظیم‌شده: {MODEL if client else 'تنظیم نشده'}\n\n"
        "مدیریت توکن‌ها از طریق متغیرهای محیطی سرور انجام می‌شود."
    )

async def answer_ai(update: Update, context: ContextTypes.DEFAULT_TYPE, prompt: str):
    if not client:
        await update.message.reply_text(
            "بخش هوش مصنوعی هنوز به کلید سرویس متصل نشده است.\n"
            "منو و راهنما فعال‌اند؛ مدیر باید OPENAI_API_KEY را در تنظیمات امن سرور وارد کند."
        )
        return
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=0.4,
        )
        text = response.choices[0].message.content or "پاسخی دریافت نشد."
        # Telegram message limit is 4096 characters
        for i in range(0, len(text), 3900):
            await update.message.reply_text(text[i:i+3900])
    except Exception:
        log.exception("AI request failed")
        await update.message.reply_text(
            "در اتصال به سرویس هوش مصنوعی مشکلی پیش آمد. لطفاً کمی بعد دوباره تلاش کن."
        )

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message.text.strip()
    if msg == "ℹ️ راهنما":
        await help_cmd(update, context)
    elif msg == "👤 پنل مدیر":
        await admin_panel(update, context)
    elif msg == "🧠 دستیار هوشمند فوتبال":
        await update.message.reply_text("سؤال فوتبالی‌ات را بنویس؛ تاکتیکی، فنی، بدنی یا آموزشی.")
    elif msg == "📋 آنالیز تاکتیکی":
        await update.message.reply_text("نام تیم، مسابقه یا سیستم بازی را بفرست تا ساختار تاکتیکی را بررسی کنیم.")
    elif msg == "🏃 آنالیز بدنی":
        await update.message.reply_text("داده‌های GPS، Sprint، HSR، RPE یا Wellness را بفرست؛ یا شاخص موردنظرت را بپرس.")
    elif msg == "🎯 طراحی تمرین":
        await update.message.reply_text("سن/سطح بازیکنان، هدف تمرین و تعداد نفرات را بفرست.")
    elif msg == "📊 گزارش بازیکن":
        await update.message.reply_text("نام/پست بازیکن و داده‌های عملکردی‌اش را بفرست.")
    elif msg == "⚽ اطلاعات مسابقات":
        await update.message.reply_text("اتصال منبع داده زنده در مرحله پیکربندی API مسابقات فعال می‌شود. برای جلوگیری از اطلاعات ساختگی، فعلاً نتیجه زنده اعلام نمی‌کنم.")
    else:
        await answer_ai(update, context, msg)

def main():
    if not TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing. Configure it in the server environment.")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    log.info("Football assistant bot is starting with long polling.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
