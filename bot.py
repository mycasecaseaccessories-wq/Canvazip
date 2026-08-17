import asyncio
import json
import os
import random
import re
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler, ConversationHandler, ContextTypes
from playwright.async_api import async_playwright

# ======================== CONFIGURATION ========================
BOT_TOKEN = "8943043490:AAF8XmgaJdEVoiJTUADKOUcbCdrA-QJt1xU"      # <--- သင့် Bot Token ထည့်ပါ
ADMIN_ID = 5568641684       # <--- သင့် Telegram User ID ထည့်ပါ (ဥပမာ 123456789)
# ================================================================

# ======================== FILE PATHS ============================
PROXY_FILE = "proxies_pool.json"
VCC_FILE = "vcc_list.json"
CARD_FILE = "card_config.json"
USERS_FILE = "users.json"
STATS_FILE = "stats.json"
# ================================================================

# ======================== GLOBAL VARIABLES =====================
PROXY_POOL = []
VCC_LIST = []
# ================================================================

# ======================== HELPER FUNCTIONS =====================
def load_json(file_path, default=None):
    if default is None:
        default = []
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except:
            return default
    return default

def save_json(file_path, data):
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)

def load_proxy_pool():
    return load_json(PROXY_FILE)

def save_proxy_pool(pool):
    save_json(PROXY_FILE, pool)

def load_vcc_list():
    return load_json(VCC_FILE)

def save_vcc_list(cards):
    save_json(VCC_FILE, cards)

def load_card_config():
    return load_json(CARD_FILE, None)

def save_card_config(card):
    save_json(CARD_FILE, card)

def update_stats():
    today = datetime.now().strftime("%Y-%m-%d")
    stats = load_json(STATS_FILE, {})
    stats[today] = stats.get(today, 0) + 1
    save_json(STATS_FILE, stats)

def get_today_stats():
    today = datetime.now().strftime("%Y-%m-%d")
    stats = load_json(STATS_FILE, {})
    return stats.get(today, 0)

# ကနဦး Load
PROXY_POOL = load_proxy_pool()
VCC_LIST = load_vcc_list()
# ================================================================

# ======================== CONVERSATION STATES ==================
EMAIL_STATE = 0
OTP_STATE = 1
REDEEM_STATE = 2
LOGIN_STATE = 3
TEAM_INVITE_STATE = 4
TEMPLATE_COPY_STATE = 5
BROADCAST_STATE = 6
EMAIL_CHECK_STATE = 7
ACCOUNT_STATUS_STATE = 8
REDEEM_AFTER_CREATE_STATE = 9
BUSINESS_TRIAL_STATE = 10
# ================================================================

# ======================== MAIN MENU (Reply Keyboard) ===========
def get_main_menu(user_id=None):
    keyboard = [
        [KeyboardButton("🚀 အကောင့်ဖွင့်မယ်"), KeyboardButton("🎁 Redeem Code")],
        [KeyboardButton("🔑 Account ဝင်မယ်"), KeyboardButton("🏷️ Status စစ်မယ်")],
        [KeyboardButton("🔎 Email ရှိမရှိစစ်"), KeyboardButton("👥 Team Invite")],
        [KeyboardButton("📅 Plan: Yearly"), KeyboardButton("📅 Plan: Monthly")],
        [KeyboardButton("💳 Trial စမ်းမယ် (VCC Auto)")],
        [KeyboardButton("📤 Proxy File တင်မယ်"), KeyboardButton("📊 Proxy စာရင်း")],
        [KeyboardButton("👁️ Headless Toggle")],
    ]
    if user_id == ADMIN_ID:
        keyboard.append([KeyboardButton("👑 Admin Panel")])
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# ======================== ADMIN INLINE MENU ====================
def get_admin_inline():
    keyboard = [
        [InlineKeyboardButton("👤 User စာရင်း", callback_data="admin_users")],
        [InlineKeyboardButton("🚫 User ပိတ်မယ်", callback_data="admin_block")],
        [InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast")],
        [InlineKeyboardButton("🔙 Back", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)

# ======================== /start COMMAND =======================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    users = load_json(USERS_FILE, {})
    users[str(user_id)] = users.get(str(user_id), 0) + 1
    save_json(USERS_FILE, users)

    await update.message.reply_text(
        f"👋 **Welcome {update.effective_user.first_name}!**\n\n"
        f"🛠️ **Canva Bot ကို ကြိုဆိုပါတယ်။**\n"
        f"အောက်က ခလုတ်တွေနဲ့ အလွယ်တကူ သုံးလို့ရပါပြီ။\n\n"
        f"📌 `/start` - ပြန်စရန်\n"
        f"📌 `/addcards` - VCC ထည့်ရန်\n"
        f"📌 `/setcard` - Default Card သတ်မှတ်ရန်",
        reply_markup=get_main_menu(user_id)
    )
    return ConversationHandler.END

# ======================== MENU HANDLER =========================
async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id

    # ---------- Business Plan ----------
    if text == "📅 Plan: Yearly":
        context.user_data['business_plan'] = 'Yearly'
        await update.message.reply_text("✅ Plan ကို `Yearly` ရွေးလိုက်ပါပြီ။", reply_markup=get_main_menu(user_id))
        return
    if text == "📅 Plan: Monthly":
        context.user_data['business_plan'] = 'Monthly'
        await update.message.reply_text("✅ Plan ကို `Monthly` ရွေးလိုက်ပါပြီ။", reply_markup=get_main_menu(user_id))
        return

    # ---------- Canva Tools ----------
    if text == "🚀 အကောင့်ဖွင့်မယ်":
        await update.message.reply_text("📧 Email လိပ်စာကို ရိုက်ထည့်ပါ။", reply_markup=get_main_menu(user_id))
        return EMAIL_STATE
    if text == "🎁 Redeem Code":
        await update.message.reply_text("🎫 Redeem Code ကို ရိုက်ထည့်ပါ။", reply_markup=get_main_menu(user_id))
        return REDEEM_STATE
    if text == "🔑 Account ဝင်မယ်":
        await update.message.reply_text("📧 `email|password` ပုံစံရိုက်ထည့်ပါ။", reply_markup=get_main_menu(user_id))
        return LOGIN_STATE
    if text == "🏷️ Status စစ်မယ်":
        await update.message.reply_text("📧 `email|password` ပုံစံရိုက်ထည့်ပါ။", reply_markup=get_main_menu(user_id))
        return ACCOUNT_STATUS_STATE
    if text == "🔎 Email ရှိမရှိစစ်":
        await update.message.reply_text("🔎 စစ်ချင်တဲ့ Email ကိုရိုက်ထည့်ပါ။", reply_markup=get_main_menu(user_id))
        return EMAIL_CHECK_STATE
    if text == "👥 Team Invite":
        await update.message.reply_text("👥 Invite ပို့ချင်တဲ့ Email ကိုရိုက်ထည့်ပါ။", reply_markup=get_main_menu(user_id))
        return TEAM_INVITE_STATE

    # ---------- Business Trial ----------
    if text == "💳 Trial စမ်းမယ် (VCC Auto)":
        await handle_business_trial_auto(update, context)
        return

    # ---------- Settings ----------
    if text == "📤 Proxy File တင်မယ်":
        await update.message.reply_text("📂 `proxies.txt` ဖိုင်ကို Attachment လုပ်ပြီး Send လုပ်ပါ။", reply_markup=get_main_menu(user_id))
        return
    if text == "📊 Proxy စာရင်း":
        count = len(PROXY_POOL)
        if count == 0:
            await update.message.reply_text("📭 Proxy မရှိသေးပါ။", reply_markup=get_main_menu(user_id))
        else:
            sample = "\n".join([f"- `{p['server']}`" for p in PROXY_POOL[:3]])
            await update.message.reply_text(f"📋 စုစုပေါင်း Proxy: `{count}` ခု\n\n{sample}...", reply_markup=get_main_menu(user_id))
        return
    if text == "👁️ Headless Toggle":
        current = context.user_data.get('headless', False)
        context.user_data['headless'] = not current
        await update.message.reply_text(f"⚙️ Headless Mode ကို `{context.user_data['headless']}` ပြောင်းလိုက်ပါပြီ။", reply_markup=get_main_menu(user_id))
        return

    # ---------- Admin ----------
    if text == "👑 Admin Panel":
        if user_id != ADMIN_ID:
            await update.message.reply_text("⛔ ခွင့်မပြုပါ။")
            return
        await update.message.reply_text("👑 **Admin Panel**\nအောက်က ခလုတ်တွေနဲ့ ရွေးပါ။", reply_markup=get_admin_inline())
        return

    await update.message.reply_text("ကျေးဇူးပြုပြီး ခလုတ်တွေကိုသာ နှိပ်ပါ။", reply_markup=get_main_menu(user_id))

# ======================== INLINE CALLBACK HANDLER ==============
async def inline_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = update.effective_user.id

    if data == "admin_users":
        users = load_json(USERS_FILE, {})
        if not users:
            await query.edit_message_text("User စာရင်းမရှိသေးဘူး။", reply_markup=get_admin_inline())
        else:
            msg = "👤 **User စာရင်း**\n" + "\n".join([f"- ID: `{u}` (Usage: {c})" for u, c in list(users.items())[:10]])
            await query.edit_message_text(msg, reply_markup=get_admin_inline())
    elif data == "admin_block":
        await query.edit_message_text("🚫 ပိတ်ချင်တဲ့ User ID ကို `/block 123456789` ဆိုပြီး ရိုက်ထည့်ပါ။", reply_markup=get_admin_inline())
    elif data == "admin_broadcast":
        await query.edit_message_text("📢 အားလုံးဆီပို့ချင်တဲ့ စာသားကို `/broadcast Hello` ဆိုပြီး ရိုက်ထည့်ပါ။", reply_markup=get_admin_inline())
    elif data == "back_main":
        await query.edit_message_text("🔙 Main Menu ကိုပြန်ရောက်ပါပြီ။")
        await query.message.reply_text("အောက်က Menu ကိုသုံးပါ။", reply_markup=get_main_menu(user_id))
    elif data == "redeem_now":
        page = context.user_data.get('temp_page')
        if not page:
            await query.edit_message_text("❌ Session သက်တမ်းကုန်သွားပါပြီ။ /start နဲ့ပြန်စပါ။")
            return
        try:
            await page.goto("https://www.canva.com/redeem/", timeout=30000)
            await query.edit_message_text("🎫 **Redeem Code ရိုက်ထည့်ပါ။**")
            return REDEEM_AFTER_CREATE_STATE
        except Exception as e:
            await query.edit_message_text(f"❌ Error: {e}")
    elif data == "logout_and_new":
        try:
            if context.user_data.get('temp_browser'):
                await context.user_data['temp_browser'].close()
            if context.user_data.get('temp_playwright'):
                await context.user_data['temp_playwright'].stop()
        except:
            pass
        context.user_data.pop('temp_page', None)
        context.user_data.pop('temp_browser', None)
        context.user_data.pop('temp_playwright', None)
        await query.edit_message_text("🚪 **Logout လုပ်ပြီးပါပြီ။**\nအကောင့်အသစ်ဖွင့်ချင်ရင် `🚀 အကောင့်ဖွင့်မယ်` ကိုနှိပ်ပါ။")
        await query.message.reply_text("အောက်က Menu ကိုသုံးပါ။", reply_markup=get_main_menu(user_id))

# ======================== EMAIL RECEIVE ========================
async def receive_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    email = update.message.text.strip()
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        await update.message.reply_text("❌ Email ပုံစံမမှန်ပါ။ ပြန်ရိုက်ပါ။")
        return EMAIL_STATE

    context.user_data['temp_email'] = email
    await update.message.reply_text(f"✅ Email `{email}` ကိုလက်ခံရရှိပါပြီ။ Canva ကိုသွားနေပါတယ်...")

    try:
        playwright = await async_playwright().start()
        is_headless = context.user_data.get('headless', False)
        browser = await playwright.chromium.launch(headless=is_headless)

        selected_proxy = random.choice(PROXY_POOL) if PROXY_POOL else None
        proxy_config = None
        if selected_proxy:
            proxy_config = {
                "server": selected_proxy["server"],
                "username": selected_proxy["username"],
                "password": selected_proxy["password"]
            }

        context_browser = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            proxy=proxy_config
        )
        page = await context_browser.new_page()

        await page.goto("https://www.canva.com/", timeout=30000)
        await page.wait_for_timeout(random.uniform(2000, 4000))

        try:
            await page.click('button:has-text("Continue with email")')
        except:
            await page.click('a:has-text("Continue with email")')
        await page.wait_for_timeout(1000)

        email_input = await page.wait_for_selector('input[type="email"]', timeout=10000)
        await email_input.fill(email)
        await page.wait_for_timeout(500)
        await page.click('button:has-text("Continue")')
        await page.wait_for_timeout(random.uniform(2000, 4000))

        context.user_data['temp_browser'] = browser
        context.user_data['temp_playwright'] = playwright
        context.user_data['temp_page'] = page

        await update.message.reply_text("📧 OTP ကုဒ်ကို ရိုက်ထည့်ပါ။")
        return OTP_STATE

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")
        return ConversationHandler.END

# ======================== OTP RECEIVE ==========================
async def receive_otp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    otp = update.message.text.strip()
    page = context.user_data.get('temp_page')
    email = context.user_data.get('temp_email')

    if not page:
        await update.message.reply_text("❌ Session မရှိတော့ဘူး။ /start နဲ့ပြန်စပါ။")
        return ConversationHandler.END

    await update.message.reply_text(f"🔑 OTP ကိုထည့်နေပါတယ်...")

    try:
        otp_inputs = await page.query_selector_all('input[inputmode="numeric"]')
        if len(otp_inputs) == 6:
            for i, digit in enumerate(otp):
                if i < len(otp_inputs):
                    await otp_inputs[i].fill(digit)
                    await page.wait_for_timeout(200)
        else:
            otp_input = await page.query_selector('input[type="text"], input[type="number"]')
            if otp_input:
                await otp_input.fill(otp)
        await page.wait_for_timeout(2000)

        await page.click('button:has-text("Continue")')
        await page.wait_for_timeout(random.uniform(3000, 5000))

        name_input = await page.wait_for_selector('input[name="name"]', timeout=10000)
        display_name = email.split("@")[0].capitalize() + str(random.randint(10, 99))
        await name_input.fill(display_name)
        await page.wait_for_timeout(500)
        await page.click('button:has-text("Continue")')
        await page.wait_for_timeout(5000)

        update_stats()

        keyboard = [
            [InlineKeyboardButton("🎁 Redeem Code ထည့်မယ်", callback_data="redeem_now")],
            [InlineKeyboardButton("🚪 Logout & Account အသစ်ဖွင့်မယ်", callback_data="logout_and_new")],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="back_main")]
        ]
        await update.message.reply_text(
            f"✅ **Account ဖွင့်ပြီးပါပြီ!**\n📧 Email: `{email}`\n👤 Name: `{display_name}`",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return ConversationHandler.END

    except Exception as e:
        await update.message.reply_text(f"❌ OTP ထည့်စဉ် Error: {e}")
        return ConversationHandler.END

# ======================== REDEEM CODE ==========================
async def handle_redeem(update: Update, context: ContextTypes.DEFAULT_TYPE):
    code = update.message.text.strip()
    await update.message.reply_text(f"🎫 `{code}` ကို ထည့်နေပါတယ်...")
    await update.message.reply_text("⏳ ဒီ Feature ကို ဆက်လက်တည်ဆောက်နေပါတယ်။")
    return ConversationHandler.END

# ======================== BUSINESS TRIAL (VCC AUTO) ============
async def handle_business_trial_auto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global VCC_LIST
    if not VCC_LIST:
        await update.message.reply_text("❌ VCC မရှိသေးဘူး။ /addcards နဲ့ထည့်ပါ။")
        return

    plan = context.user_data.get('business_plan', 'Yearly')
    await update.message.reply_text(f"💳 Trial စမ်းနေပါတယ်... (Plan: {plan})")

    for idx, card in enumerate(VCC_LIST):
        try:
            playwright = await async_playwright().start()
            browser = await playwright.chromium.launch(headless=context.user_data.get('headless', False))
            page = await browser.new_page()

            await page.goto("https://www.canva.com/business/")
            await page.wait_for_timeout(2000)
            await page.click('button:has-text("Try it free")')
            await page.wait_for_timeout(2000)
            await page.click('button:has-text("Choose Business")')
            await page.wait_for_timeout(2000)
            if plan == "Monthly":
                await page.click('button:has-text("Monthly")')
            else:
                await page.click('button:has-text("Yearly")')
            await page.wait_for_timeout(1000)
            await page.click('button:has-text("Continue")')
            await page.wait_for_timeout(3000)

            await page.fill('input[name="cardnumber"]', card["card_number"])
            await page.fill('input[name="expiry"]', card["expiry"])
            await page.fill('input[name="cvc"]', card["cvc"])
            await page.wait_for_timeout(1000)

            # Country ကို Auto ရွေးမယ်
            try:
                country_dropdown = await page.query_selector('select[name="country"]')
                if country_dropdown:
                    await country_dropdown.select_option(label=card.get("country", "Myanmar"))
            except:
                pass

            await page.click('button:has-text("Get your free trial")')
            await page.wait_for_timeout(5000)

            content = await page.content()
            if "success" in content.lower() or "dashboard" in page.url:
                await update.message.reply_text(
                    f"✅ **Trial အောင်မြင်ပါပြီ!**\n"
                    f"💳 Card: `{card['card_number'][:4]}****{card['card_number'][-4:]}`"
                )
                await browser.close()
                await playwright.stop()
                return
            else:
                await update.message.reply_text(f"⚠️ Card {idx+1} မအောင်မြင်ဘူး။ နောက်တစ်ခုပြောင်းမယ်။")
                await browser.close()
                await playwright.stop()
        except Exception as e:
            await update.message.reply_text(f"❌ Card {idx+1} Error: {e}")
            continue

    await update.message.reply_text("❌ VCC အကုန်လုံး မအောင်မြင်ဘူး။")

# ======================== ADD CARDS COMMAND ====================
async def add_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global VCC_LIST
    if not context.args:
        await update.message.reply_text("❌ /addcards card_number|expiry|cvc|country")
        return

    raw = context.args[0]
    parts = raw.split('|')
    if len(parts) < 3:
        await update.message.reply_text("❌ ပုံစံမှားတယ်။ (card_number|expiry|cvc|country)")
        return

    card = {
        "card_number": parts[0].replace(" ", ""),
        "expiry": parts[1],
        "cvc": parts[2],
        "country": parts[3] if len(parts) > 3 else "Myanmar"
    }
    VCC_LIST.append(card)
    save_vcc_list(VCC_LIST)
    await update.message.reply_text(f"✅ Card ထည့်ပြီးပါပြီ။ (စုစုပေါင်း {len(VCC_LIST)} ခု)")

# ======================== SET DEFAULT CARD =====================
async def set_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ /setcard card_number|expiry|cvc|country")
        return
    raw = context.args[0]
    parts = raw.split('|')
    if len(parts) < 3:
        await update.message.reply_text("❌ ပုံစံမှားတယ်။")
        return
    card = {
        "card_number": parts[0].replace(" ", ""),
        "expiry": parts[1],
        "cvc": parts[2],
        "country": parts[3] if len(parts) > 3 else "Myanmar"
    }
    save_card_config(card)
    await update.message.reply_text(f"✅ Default Card သိမ်းပြီးပါပြီ။ `{card['card_number'][:4]}****{card['card_number'][-4:]}`")

# ======================== PROXY FILE UPLOAD ====================
async def handle_proxy_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global PROXY_POOL
    doc = update.message.document
    if not doc.mime_type == "text/plain":
        await update.message.reply_text("❌ .txt ဖိုင်ကိုသာတင်ပါ။")
        return

    file = await doc.get_file()
    content = await file.download_as_bytearray()
    try:
        text = content.decode('utf-8')
        new_pool = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            parts = line.split(':', 3)
            if len(parts) == 4:
                ip, port, user, pwd = parts
                new_pool.append({
                    "server": f"http://{ip}:{port}",
                    "username": user,
                    "password": pwd
                })
        if new_pool:
            PROXY_POOL = new_pool
            save_proxy_pool(PROXY_POOL)
            await update.message.reply_text(f"✅ Proxy {len(PROXY_POOL)} ခုကို ထည့်သွင်းလိုက်ပါပြီ။")
        else:
            await update.message.reply_text("❌ ဖိုင်ထဲမှာ Proxy Format မတွေ့ဘူး။")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

# ======================== DUMMY HANDLERS =======================
async def handle_login(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔑 Login Feature - ဆက်လက်တည်ဆောက်နေပါတယ်။")
    return ConversationHandler.END

async def handle_account_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🏷️ Status Feature - ဆက်လက်တည်ဆောက်နေပါတယ်။")
    return ConversationHandler.END

async def handle_email_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔎 Email Check Feature - ဆက်လက်တည်ဆောက်နေပါတယ်။")
    return ConversationHandler.END

async def handle_team_invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👥 Team Invite Feature - ဆက်လက်တည်ဆောက်နေပါတယ်။")
    return ConversationHandler.END

async def handle_template_copy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📋 Template Copy Feature - ဆက်လက်တည်ဆောက်နေပါတယ်။")
    return ConversationHandler.END

async def handle_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📢 Broadcast Feature - ဆက်လက်တည်ဆောက်နေပါတယ်။")
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ လုပ်ဆောင်ချက်ကို ဖျက်သိမ်းလိုက်ပါပြီ။")
    return ConversationHandler.END

# ======================== MAIN FUNCTION ========================
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            EMAIL_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_email)],
            OTP_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_otp)],
            REDEEM_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_redeem)],
            LOGIN_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_login)],
            TEAM_INVITE_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_team_invite)],
            TEMPLATE_COPY_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_template_copy)],
            BROADCAST_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_broadcast)],
            EMAIL_CHECK_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_email_check)],
            ACCOUNT_STATUS_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_account_status)],
            REDEEM_AFTER_CREATE_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_redeem)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    app.add_handler(conv_handler)

    app.add_handler(CommandHandler("addcards", add_card))
    app.add_handler(CommandHandler("setcard", set_card))
    app.add_handler(CallbackQueryHandler(inline_callback))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_proxy_file))
    app.add_handler(MessageHandler(filters.Regex("^(🚀|🎁|🔑|🏷️|🔎|👥|📅|💳|📤|📊|👁️|👑).*"), menu_handler))

    print("🤖 Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()