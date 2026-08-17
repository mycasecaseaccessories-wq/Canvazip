#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import json
import random
import re
import time
import threading
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler, ConversationHandler, ContextTypes

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

# ======================== CONFIGURATION ========================
BOT_TOKEN = "8943043490:AAF8XmgaJdEVoiJTUADKOUcbCdrA-QJt1xU"      # <--- သင့် Bot Token ထည့်ပါ
ADMIN_ID = 5568641684       # <--- သင့် Telegram User ID ထည့်ပါ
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

# ======================== SELENIUM DRIVER =======================
def get_driver(headless=False, proxy=None):
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1280,800")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)

    if proxy:
        options.add_argument(f"--proxy-server={proxy['server']}")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver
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

# ======================== MAIN MENU ============================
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

def get_admin_inline():
    keyboard = [
        [InlineKeyboardButton("👤 User စာရင်း", callback_data="admin_users")],
        [InlineKeyboardButton("🚫 User ပိတ်မယ်", callback_data="admin_block")],
        [InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast")],
        [InlineKeyboardButton("🔙 Back", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)

# ======================== /start ===============================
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

    if text == "📅 Plan: Yearly":
        context.user_data['business_plan'] = 'Yearly'
        await update.message.reply_text("✅ Plan ကို `Yearly` ရွေးလိုက်ပါပြီ။", reply_markup=get_main_menu(user_id))
        return
    if text == "📅 Plan: Monthly":
        context.user_data['business_plan'] = 'Monthly'
        await update.message.reply_text("✅ Plan ကို `Monthly` ရွေးလိုက်ပါပြီ။", reply_markup=get_main_menu(user_id))
        return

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

    if text == "💳 Trial စမ်းမယ် (VCC Auto)":
        await handle_business_trial_auto(update, context)
        return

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

    if text == "👑 Admin Panel":
        if user_id != ADMIN_ID:
            await update.message.reply_text("⛔ ခွင့်မပြုပါ။")
            return
        await update.message.reply_text("👑 **Admin Panel**\nအောက်က ခလုတ်တွေနဲ့ ရွေးပါ။", reply_markup=get_admin_inline())
        return

    await update.message.reply_text("ကျေးဇူးပြုပြီး ခလုတ်တွေကိုသာ နှိပ်ပါ။", reply_markup=get_main_menu(user_id))

# ======================== INLINE CALLBACK ======================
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
        driver = context.user_data.get('temp_driver')
        if not driver:
            await query.edit_message_text("❌ Session သက်တမ်းကုန်သွားပါပြီ။ /start နဲ့ပြန်စပါ။")
            return
        try:
            driver.get("https://www.canva.com/redeem/")
            time.sleep(2)
            await query.edit_message_text("🎫 **Redeem Code ရိုက်ထည့်ပါ။**")
            return REDEEM_AFTER_CREATE_STATE
        except Exception as e:
            await query.edit_message_text(f"❌ Error: {e}")
    elif data == "logout_and_new":
        driver = context.user_data.get('temp_driver')
        if driver:
            try:
                driver.quit()
            except:
                pass
        context.user_data.pop('temp_driver', None)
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
        headless = context.user_data.get('headless', False)
        selected_proxy = random.choice(PROXY_POOL) if PROXY_POOL else None
        proxy_config = None
        if selected_proxy:
            proxy_config = {"server": selected_proxy["server"]}
            await update.message.reply_text(f"🌐 သုံးနေတဲ့ Proxy: `{selected_proxy['server']}`")

        driver = get_driver(headless=headless, proxy=proxy_config)
        driver.get("https://www.canva.com/")
        time.sleep(random.uniform(2, 4))

        # Continue with email
        try:
            driver.find_element(By.XPATH, "//button[contains(text(), 'Continue with email')]").click()
        except:
            driver.find_element(By.XPATH, "//a[contains(text(), 'Continue with email')]").click()
        time.sleep(1)

        # Email ထည့်ပါ
        email_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'input[type="email"]'))
        )
        email_input.send_keys(email)
        time.sleep(0.5)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Continue')]").click()
        time.sleep(random.uniform(2, 4))

        context.user_data['temp_driver'] = driver
        await update.message.reply_text("📧 OTP ကုဒ်ကို ရိုက်ထည့်ပါ။")
        return OTP_STATE

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")
        return ConversationHandler.END

# ======================== OTP RECEIVE ==========================
async def receive_otp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    otp = update.message.text.strip()
    driver = context.user_data.get('temp_driver')
    email = context.user_data.get('temp_email')

    if not driver:
        await update.message.reply_text("❌ Session မရှိတော့ဘူး။ /start နဲ့ပြန်စပါ။")
        return ConversationHandler.END

    await update.message.reply_text(f"🔑 OTP ကိုထည့်နေပါတယ်...")

    try:
        # OTP ထည့်ပါ
        otp_inputs = driver.find_elements(By.CSS_SELECTOR, 'input[inputmode="numeric"]')
        if len(otp_inputs) == 6:
            for i, digit in enumerate(otp):
                if i < len(otp_inputs):
                    otp_inputs[i].send_keys(digit)
                    time.sleep(0.2)
        else:
            otp_input = driver.find_element(By.CSS_SELECTOR, 'input[type="text"], input[type="number"]')
            otp_input.send_keys(otp)
        time.sleep(2)

        driver.find_element(By.XPATH, "//button[contains(text(), 'Continue')]").click()
        time.sleep(random.uniform(3, 5))

        # Name ထည့်ပါ
        name_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'input[name="name"]'))
        )
        display_name = email.split("@")[0].capitalize() + str(random.randint(10, 99))
        name_input.clear()
        name_input.send_keys(display_name)
        time.sleep(0.5)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Continue')]").click()
        time.sleep(5)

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

# ======================== REDEEM AFTER CREATE ==================
async def handle_redeem_after_create(update: Update, context: ContextTypes.DEFAULT_TYPE):
    code = update.message.text.strip()
    driver = context.user_data.get('temp_driver')

    if not driver:
        await update.message.reply_text("❌ Session မရှိတော့ဘူး။ /start နဲ့ပြန်စပါ။")
        return ConversationHandler.END

    await update.message.reply_text(f"🎫 `{code}` ကို ထည့်နေပါတယ်...")

    try:
        # Redeem Page မှာ Code ထည့်ပါ
        code_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'input[placeholder*="code"], input[placeholder*="Code"]'))
        )
        code_input.send_keys(code)
        time.sleep(0.5)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Redeem')]").click()
        time.sleep(3)

        content = driver.page_source
        if "success" in content.lower() or "thank you" in content.lower():
            await update.message.reply_text("✅ **Redeem အောင်မြင်ပါပြီ!** 🎉")
        else:
            await update.message.reply_text("⚠️ Redeem မအောင်မြင်ဘူး။ (Code မှား/သက်တမ်းကုန်)")

        return ConversationHandler.END

    except Exception as e:
        await update.message.reply_text(f"❌ Redeem Error: {e}")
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
        driver = None
        try:
            headless = context.user_data.get('headless', False)
            driver = get_driver(headless=headless)
            driver.get("https://www.canva.com/business/")
            time.sleep(2)
            driver.find_element(By.XPATH, "//button[contains(text(), 'Try it free')]").click()
            time.sleep(2)
            driver.find_element(By.XPATH, "//button[contains(text(), 'Choose Business')]").click()
            time.sleep(2)
            if plan == "Monthly":
                driver.find_element(By.XPATH, "//button[contains(text(), 'Monthly')]").click()
            else:
                driver.find_element(By.XPATH, "//button[contains(text(), 'Yearly')]").click()
            time.sleep(1)
            driver.find_element(By.XPATH, "//button[contains(text(), 'Continue')]").click()
            time.sleep(3)

            # Card Form
            driver.find_element(By.CSS_SELECTOR, 'input[name="cardnumber"]').send_keys(card["card_number"])
            driver.find_element(By.CSS_SELECTOR, 'input[name="expiry"]').send_keys(card["expiry"])
            driver.find_element(By.CSS_SELECTOR, 'input[name="cvc"]').send_keys(card["cvc"])
            time.sleep(1)

            try:
                country_dropdown = driver.find_element(By.CSS_SELECTOR, 'select[name="country"]')
                country_dropdown.send_keys(card.get("country", "Myanmar"))
            except:
                pass

            driver.find_element(By.XPATH, "//button[contains(text(), 'Get your free trial')]").click()
            time.sleep(5)

            if "dashboard" in driver.current_url or "success" in driver.page_source.lower():
                await update.message.reply_text(
                    f"✅ **Trial အောင်မြင်ပါပြီ!**\n💳 Card: `{card['card_number'][:4]}****{card['card_number'][-4:]}`"
                )
                driver.quit()
                return
            else:
                await update.message.reply_text(f"⚠️ Card {idx+1} မအောင်မြင်ဘူး။ နောက်တစ်ခုပြောင်းမယ်။")
                driver.quit()
        except Exception as e:
            await update.message.reply_text(f"❌ Card {idx+1} Error: {e}")
            if driver:
                driver.quit()
            continue

    await update.message.reply_text("❌ VCC အကုန်လုံး မအောင်မြင်ဘူး။")

# ======================== DUMMY HANDLERS =======================
async def handle_redeem(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🎫 Redeem Feature - ဆက်လက်တည်ဆောက်နေပါတယ်။")
    return ConversationHandler.END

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

# ======================== ADD CARDS ============================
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

# ======================== SET CARD =============================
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
                new_pool.append({"server": f"http://{ip}:{port}", "username": user, "password": pwd})
        if new_pool:
            PROXY_POOL = new_pool
            save_proxy_pool(PROXY_POOL)
            await update.message.reply_text(f"✅ Proxy {len(PROXY_POOL)} ခုကို ထည့်သွင်းလိုက်ပါပြီ။")
        else:
            await update.message.reply_text("❌ ဖိုင်ထဲမှာ Proxy Format မတွေ့ဘူး။")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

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
            REDEEM_AFTER_CREATE_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_redeem_after_create)],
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