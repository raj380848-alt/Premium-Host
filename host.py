import subprocess
import sys
import os

# Auto-install required packages
def install_packages():
    packages = ['aiogram==3.2.0', 'requests']
    for package in packages:
        try:
            __import__(package.split('==')[0])
        except ImportError:
            print(f"📦 Installing {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])

install_packages()

# Now import all required modules
import logging
import json
import requests
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram import F

# --- কনফিগারেশন ---
API_TOKEN = '8497840119:AAGk_enxb7oL5WnWNmnpDgEeGtAfFuhXVkQ'
ADMIN_ID = 8084694525
WEB_SERVER_URL = "http://mahfuzahmedchy.com/host.php"
SECRET_TOKEN = "CXOFB_SECURE_TOKEN_2026"
CHANNELS = ["@rajexpilot", "@LootFactoryX0"]
BOT_NAME = "Xpilot"
DEV_NAME = "Xpilot"

# --- ডাটাবেস ---
DB_FILE = "database.json"
def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f: return json.load(f)
    return {"users": {}, "config": {"bonus": 2, "refer": 4}}

def save_db(data):
    with open(DB_FILE, "w") as f: json.dump(data, f, indent=4)

db = load_db()
bot = Bot(token=API_TOKEN, parse_mode="HTML")
dp = Dispatcher()

# --- কীবোর্ডস ---
def main_menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(KeyboardButton("🚀 Host File"))
    kb.row(KeyboardButton("💰 Balance"), KeyboardButton("🎁 Bonus"))
    kb.row(KeyboardButton("👥 Refer"), KeyboardButton("📊 Stats"))
    kb.row(KeyboardButton("👨‍💻 Developer"))
    return kb

def join_kb():
    mk = InlineKeyboardMarkup(row_width=1)
    for ch in CHANNELS:
        mk.add(InlineKeyboardButton(f"📢 Join {ch}", url=f"https://t.me/{ch[1:]}"))
    mk.add(InlineKeyboardButton("✅ Verify Membership", callback_data="check_v"))
    return mk

# মেম্বারশিপ চেক
async def is_joined(uid):
    for ch in CHANNELS:
        try:
            member = await bot.get_chat_member(ch, uid)
            if member.status in ["left", "kicked"]: return False
        except: return False
    return True

# --- হ্যান্ডলারস ---
@dp.message(Command("start"))
async def start(message: types.Message):
    uid = str(message.from_user.id)
    if uid not in db["users"]:
        db["users"][uid] = {"points": 0, "claimed": False}
        args = message.text.split()
        if len(args) > 1 and args[1].isdigit() and args[1] in db["users"] and args[1] != uid:
            db["users"][args[1]]["points"] += db["config"]["refer"]
            try: await bot.send_message(args[1], f"🎉 Refer Success! +{db['config']['refer']} Pts")
            except: pass
        save_db(db)
    await message.answer(f"👋 <b>Welcome to {BOT_NAME} Bot!</b>\n\nJoin our channels to start.", reply_markup=join_kb())

@dp.callback_query(F.data == "check_v")
async def verify(call: types.CallbackQuery):
    if await is_joined(call.from_user.id):
        await call.message.answer(f"✨ <b>Verified!</b> Menu Unlocked.\n\nPowered by {DEV_NAME}", reply_markup=main_menu())
        await call.answer()
    else:
        await call.answer("❌ Please join all channels first!", show_alert=True)

@dp.message(F.text.in_(["🚀 Host File", "💰 Balance", "🎁 Bonus", "👥 Refer", "📊 Stats", "👨‍💻 Developer"]))
async def handle_menu(message: types.Message):
    if not await is_joined(message.from_user.id):
        return await message.answer("⚠️ Join Channels First!", reply_markup=join_kb())
    
    uid = str(message.from_user.id)
    txt = message.text

    if txt == "💰 Balance":
        await message.answer(f"💳 <b>Balance:</b> {db['users'][uid]['points']} Points")
    elif txt == "🎁 Bonus":
        if db["users"][uid].get("claimed"):
            await message.answer("❌ Already claimed today!")
        else:
            db["users"][uid]["points"] += db["config"]["bonus"]
            db["users"][uid]["claimed"] = True
            save_db(db)
            await message.answer(f"🎁 Bonus +{db['config']['bonus']} Points added!")
    elif txt == "👥 Refer":
        me = await bot.get_me()
        await message.answer(f"👥 <b>Referral Link:</b>\n<code>https://t.me/{me.username}?start={uid}</code>\n\n💡 Share this link and earn points!")
    elif txt == "📊 Stats":
        await message.answer(f"📊 <b>Bot Statistics</b>\n━━━━━━━━━━━━\n👥 <b>Total Users:</b> {len(db['users'])}\n🌐 <b>Server:</b> Online\n👨‍💻 <b>Developer:</b> {DEV_NAME}")
    elif txt == "🚀 Host File":
        await message.answer(f"💎 <b>{BOT_NAME} Hosting</b>\n━━━━━━━━━━━━\n📥 এখন আপনার ফাইল বা ফটোটি পাঠান।\n\n⚡ Developed by {DEV_NAME}")
    elif txt == "👨‍💻 Developer":
        await message.answer(f"👨‍💻 <b>Developer Information</b>\n━━━━━━━━━━━━\n\n🔹 <b>Name:</b> {DEV_NAME}\n🔹 <b>Bot:</b> {BOT_NAME}\n🔹 <b>Version:</b> 2.0\n🔹 <b>Support:</b> @rajexpilot\n\n💡 For any issues, contact @rajexpilot")

@dp.message(F.document | F.photo)
async def handle_upload(message: types.Message):
    if not await is_joined(message.from_user.id): return
    uid = str(message.from_user.id)
    
    # Check if user exists in db
    if uid not in db["users"]:
        db["users"][uid] = {"points": 0, "claimed": False}
        save_db(db)
    
    if db["users"][uid]["points"] < 1:
        return await message.answer("⚠️ Need 1 point to host a file.\n\n💡 Get points via Bonus or Refer!")

    # Handle both document and photo
    if message.document:
        file_obj = message.document
        f_name = file_obj.file_name or f"file_{uid}.bin"
    elif message.photo:
        file_obj = message.photo[-1]
        f_name = f"photo_{uid}.jpg"
    else:
        return await message.answer("⚠️ Please send a document or photo.")

    # Check file extension
    if f_name and f_name.lower().endswith('.php'):
        return await message.answer("🚫 PHP files are restricted for security.")

    try:
        f_info = await bot.get_file(file_obj.file_id)
        status_msg = await message.answer("⌛ <b>Hosting your file...</b>\n\n⚡ Powered by Xpilot")
        
        t_url = f"https://api.telegram.org/file/bot{API_TOKEN}/{f_info.file_path}"
        
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        payload = {'token': SECRET_TOKEN, 'file_url': t_url, 'name': f_name}

        req = requests.post(WEB_SERVER_URL, data=payload, headers=headers, timeout=30)
        res = req.json()
        
        if res.get("status") == "success":
            db["users"][uid]["points"] -= 1
            save_db(db)
            await status_msg.edit_text(f"✅ <b>Successfully Hosted!</b>\n\n🌐 <b>URL:</b> {res['url']}\n\n👨‍💻 Developed by {DEV_NAME}", disable_web_page_preview=True)
        else:
            await status_msg.edit_text(f"❌ Error: {res.get('message', 'Unknown error')}\n\nPlease try again later.")
    except requests.exceptions.Timeout:
        await status_msg.edit_text("❌ <b>Request Timeout!</b>\n\nServer is taking too long to respond. Please try again later.")
    except requests.exceptions.ConnectionError:
        await status_msg.edit_text("❌ <b>Connection Error!</b>\n\nCannot connect to hosting server. Please try again later.")
    except Exception as e:
        await status_msg.edit_text(f"❌ <b>Error!</b>\n{str(e)[:100]}\n\nContact @rajexpilot for support.")

# --- অ্যাডমিন কমান্ডস ---
@dp.message(Command("broadcast"))
async def broadcast(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    txt = message.text.replace("/broadcast", "").strip()
    if not txt:
        return await message.answer("⚠️ Usage: /broadcast <message>")
    count = 0
    for u in db["users"]:
        try:
            await bot.send_message(int(u), f"📢 <b>Broadcast from {BOT_NAME}</b>\n\n{txt}\n\n━━━━━━━━━━━━\n👨‍💻 {DEV_NAME}")
            count += 1
            await asyncio.sleep(0.1)  # To avoid rate limiting
        except: pass
    await message.answer(f"✅ Broadcast sent to {count} users.")

@dp.message(Command("bonus"))
@dp.message(Command("refer"))
async def edit_pts(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer(f"⚠️ Usage: /{parts[0][1:]} <number>")
    
    val = int(parts[1])
    key = parts[0][1:]  # 'bonus' or 'refer'
    db["config"][key] = val
    save_db(db)
    await message.answer(f"✅ {key} points set to {val} by {DEV_NAME}")

@dp.message(Command("stats"))
async def admin_stats(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    total_users = len(db['users'])
    total_points = sum(user['points'] for user in db['users'].values())
    await message.answer(f"📊 <b>Admin Statistics</b>\n━━━━━━━━━━━━\n👥 Total Users: {total_users}\n💎 Total Points: {total_points}\n👨‍💻 Developer: {DEV_NAME}")

@dp.message(Command("reset"))
async def reset_user(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer("⚠️ Usage: /reset <user_id>")
    
    uid = parts[1]
    if uid in db["users"]:
        db["users"][uid] = {"points": 0, "claimed": False}
        save_db(db)
        await message.answer(f"✅ User {uid} has been reset.")
    else:
        await message.answer(f"❌ User {uid} not found.")

@dp.message(Command("setpoints"))
async def set_points(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    parts = message.text.split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        return await message.answer("⚠️ Usage: /setpoints <user_id> <points>")
    
    uid = parts[1]
    points = int(parts[2])
    if uid in db["users"]:
        db["users"][uid]["points"] = points
        save_db(db)
        await message.answer(f"✅ User {uid} points set to {points}.")
    else:
        await message.answer(f"❌ User {uid} not found.")

# --- Main execution ---
async def main():
    print("=" * 50)
    print(f"🤖 {BOT_NAME} Bot Started Successfully!")
    print(f"👨‍💻 Developer: {DEV_NAME}")
    print(f"📢 Channels: {', '.join(CHANNELS)}")
    print(f"👥 Total Users: {len(db['users'])}")
    print("🔄 Bot is running...")
    print("=" * 50)
    
    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user.")
    except Exception as e:
        print(f"❌ Error: {e}")