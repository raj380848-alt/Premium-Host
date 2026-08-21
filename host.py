# ====================================================
#               MADE BY XPILIOT
#     PRIME HOSTING SERVER v4.5 (RAILWAY READY)
#     WITH AUTO MODULE INSTALLER
# ====================================================

import os
import sys
import sqlite3
import subprocess
import time
import random
import string
import threading
import re
import ast
from datetime import datetime, timedelta
from telebot import TeleBot, types
import qrcode

# ==================== RAILWAY CONFIGURATION ====================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8551428121:AAF47JeY-D7AK2rAhC908jGjesBTEpasl14")
BOT_USERNAME = os.environ.get("BOT_USERNAME", "xpliot_bot")
ADMIN_ID = int(os.environ.get("ADMIN_ID", 8084694525))
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "Xpiliotraj")
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "rajexpilot")

HOST_DIR = "hosted_files"
MAX_LOG_SIZE_MB = 5

# Default Values (User can change via Bot)
config = {
    "upi_id": "raj42006@fam",
    "price_amount": 99,
    "price_days": 30,
    "free_limit": 2,
    "prime_limit": 5
}

os.makedirs(HOST_DIR, exist_ok=True)

# ⚡ Multi-Threaded Bot Instance
bot = TeleBot(BOT_TOKEN, threaded=True, num_threads=50)

# ==================== DATABASE SETUP ====================
def get_db():
    conn = sqlite3.connect("hosting_data.db", check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=30000;")
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    # USERS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            is_prime INTEGER DEFAULT 0,
            prime_expire TEXT DEFAULT NULL,
            referred_by INTEGER DEFAULT NULL,
            referral_count INTEGER DEFAULT 0
        )
    """)
    # BOTS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS hosted_bots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            filename TEXT,
            filepath TEXT,
            logpath TEXT,
            pid INTEGER DEFAULT NULL,
            status TEXT DEFAULT 'stopped',
            auto_guard INTEGER DEFAULT 1,
            speed_boost INTEGER DEFAULT 0,
            requirements TEXT DEFAULT NULL
        )
    """)
    # CODES TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prime_codes (
            code TEXT PRIMARY KEY,
            days INTEGER
        )
    """)
    # CONFIG TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS config (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    
    # Insert default config values if not exists
    default_config = {
        "upi_id": "raj42006@fam",
        "price_amount": "99",
        "price_days": "30",
        "free_limit": "2",
        "prime_limit": "5"
    }
    for k, v in default_config.items():
        cursor.execute("INSERT OR IGNORE INTO config (key, value) VALUES (?, ?)", (k, v))
    
    conn.commit()
    conn.close()

init_db()

# ==================== LOAD & RELOAD CONFIG ====================
def load_config():
    global config
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM config")
    rows = cursor.fetchall()
    conn.close()
    for row in rows:
        if row['key'] in config:
            if row['key'] in ["price_amount", "price_days", "free_limit", "prime_limit"]:
                config[row['key']] = int(row['value'])
            else:
                config[row['key']] = row['value']

# Load config on start
load_config()

# ==================== AUTO MODULE DETECTION & INSTALLER ====================
def detect_imports(filepath):
    """
    Detect all import statements from a Python file.
    Returns a list of module names that need to be installed.
    """
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Remove comments and strings to avoid false positives
        # Remove multiline strings
        content = re.sub(r'"""[\s\S]*?"""', '', content)
        content = re.sub(r"'''[\s\S]*?'''", '', content)
        # Remove single line comments
        content = re.sub(r'#.*$', '', content, flags=re.MULTILINE)
        
        imported_modules = set()
        
        # Parse the AST
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                # import x, y, z
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        module_name = alias.name.split('.')[0]  # Get top-level module
                        if not module_name.startswith('_'):
                            imported_modules.add(module_name)
                
                # from x import y, z
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        module_name = node.module.split('.')[0]
                        if not module_name.startswith('_'):
                            imported_modules.add(module_name)
        except SyntaxError:
            # If AST parsing fails, fallback to regex
            print(f"⚠️ AST parsing failed for {filepath}, using regex fallback")
            # Match import statements using regex
            import_patterns = [
                r'^import\s+([a-zA-Z_][a-zA-Z0-9_]*)',  # import module
                r'^from\s+([a-zA-Z_][a-zA-Z0-9_]*)',    # from module import
                r'^import\s+([a-zA-Z_][a-zA-Z0-9_]*)',  # import module as alias
            ]
            for pattern in import_patterns:
                matches = re.findall(pattern, content, re.MULTILINE)
                for match in matches:
                    if not match.startswith('_'):
                        imported_modules.add(match.split('.')[0])
        
        # Remove built-in modules and standard library modules
        standard_modules = {
            'os', 'sys', 'math', 'random', 'datetime', 'time', 'json', 're',
            'string', 'collections', 'itertools', 'functools', 'typing',
            'abc', 'argparse', 'array', 'atexit', 'base64', 'binascii',
            'bisect', 'builtins', 'bz2', 'calendar', 'cgi', 'cmath',
            'codecs', 'compileall', 'concurrent', 'configparser',
            'contextlib', 'copy', 'csv', 'ctypes', 'curses', 'dbm',
            'decimal', 'difflib', 'dis', 'doctest', 'email', 'encodings',
            'enum', 'errno', 'faulthandler', 'fcntl', 'filecmp',
            'fileinput', 'fnmatch', 'fractions', 'ftplib', 'gc',
            'getopt', 'getpass', 'gettext', 'glob', 'grp', 'gzip',
            'hashlib', 'heapq', 'hmac', 'html', 'http', 'imaplib',
            'imp', 'importlib', 'inspect', 'io', 'ipaddress', 'itertools',
            'json', 'keyword', 'linecache', 'locale', 'logging', 'lzma',
            'mailbox', 'mailcap', 'marshal', 'mimetypes', 'mmap', 'modulefinder',
            'msilib', 'msvcrt', 'multiprocessing', 'netrc', 'nis', 'nntplib',
            'numbers', 'opcode', 'operator', 'optparse', 'os', 'pathlib',
            'pdb', 'pickle', 'pipes', 'pkgutil', 'platform', 'plistlib',
            'poplib', 'posix', 'pprint', 'profile', 'pstats', 'pty',
            'pwd', 'py_compile', 'pyclbr', 'pydoc', 'queue', 'quopri',
            'random', 're', 'readline', 'reprlib', 'resource', 'rlcompleter',
            'runpy', 'sched', 'secrets', 'select', 'selectors', 'shelve',
            'shlex', 'shutil', 'signal', 'site', 'smtpd', 'smtplib',
            'sndhdr', 'socket', 'socketserver', 'sqlite3', 'ssl', 'stat',
            'statistics', 'string', 'stringprep', 'struct', 'subprocess',
            'sunau', 'symtable', 'sys', 'sysconfig', 'syslog', 'tabnanny',
            'tarfile', 'telnetlib', 'tempfile', 'termios', 'textwrap',
            'threading', 'time', 'timeit', 'tkinter', 'token', 'tokenize',
            'trace', 'traceback', 'tracemalloc', 'tty', 'turtle', 'types',
            'typing', 'unicodedata', 'unittest', 'urllib', 'uu', 'uuid',
            'venv', 'warnings', 'wave', 'weakref', 'webbrowser', 'wsgiref',
            'xdrlib', 'xml', 'xmlrpc', 'zipapp', 'zipfile', 'zipimport',
            'zlib'
        }
        
        # Filter out standard library modules
        imported_modules = {m for m in imported_modules if m not in standard_modules}
        
        return list(imported_modules)
    
    except Exception as e:
        print(f"Error detecting imports: {e}")
        return []

def install_modules(modules):
    """
    Install required modules using pip.
    Returns (success_count, failed_modules)
    """
    if not modules:
        return 0, []
    
    installed = []
    failed = []
    
    for module in modules:
        try:
            # First try to import the module
            try:
                __import__(module)
                installed.append(module)
                continue
            except ImportError:
                pass
            
            # Install using pip
            print(f"📦 Installing module: {module}")
            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", module],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                installed.append(module)
                print(f"✅ Installed: {module}")
            else:
                # Try with different name if it fails (common cases)
                alt_names = {
                    'PIL': 'Pillow',
                    'cv2': 'opencv-python',
                    'sklearn': 'scikit-learn',
                    'yaml': 'pyyaml',
                    'bs4': 'beautifulsoup4',
                    'MySQLdb': 'mysqlclient',
                    'psycopg2': 'psycopg2-binary',
                }
                if module in alt_names:
                    alt_result = subprocess.run(
                        [sys.executable, "-m", "pip", "install", alt_names[module]],
                        capture_output=True,
                        text=True,
                        timeout=60
                    )
                    if alt_result.returncode == 0:
                        installed.append(module)
                        print(f"✅ Installed: {module} (as {alt_names[module]})")
                        continue
                
                failed.append(module)
                print(f"❌ Failed to install: {module}")
                
        except subprocess.TimeoutExpired:
            failed.append(module)
            print(f"⏰ Timeout installing: {module}")
        except Exception as e:
            failed.append(module)
            print(f"❌ Error installing {module}: {e}")
    
    return len(installed), failed

def auto_install_requirements(filepath):
    """
    Auto-detect and install requirements for a Python file.
    Returns (success_count, failed_modules, all_requirements)
    """
    print(f"🔍 Analyzing: {filepath}")
    
    # Detect imports
    modules = detect_imports(filepath)
    
    if not modules:
        print("✅ No external dependencies detected.")
        return 0, [], []
    
    print(f"📦 Detected modules: {', '.join(modules)}")
    
    # Install modules
    success_count, failed = install_modules(modules)
    
    return success_count, failed, modules

# ==================== HELPER FUNCTIONS ====================
def register_user(user_id, ref_by=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
    if not cursor.fetchone():
        if ref_by and ref_by != user_id:
            cursor.execute("INSERT INTO users (user_id, referred_by) VALUES (?, ?)", (user_id, ref_by))
            cursor.execute("UPDATE users SET referral_count = referral_count + 1 WHERE user_id = ?", (ref_by,))
            cursor.execute("SELECT referral_count FROM users WHERE user_id = ?", (ref_by,))
            ref_row = cursor.fetchone()
            if ref_row and ref_row['referral_count'] % 3 == 0:
                add_prime_days(ref_by, 1)
                try:
                    bot.send_message(ref_by, "🎉 **Referral Bonus!** Received 1 day of FREE Prime VIP access.")
                except Exception:
                    pass
        else:
            cursor.execute("INSERT INTO users (user_id) VALUES (?)", (user_id,))
        conn.commit()
    conn.close()

def is_prime_user(user_id):
    if user_id == ADMIN_ID:
        return True
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT is_prime, prime_expire FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    if row and row['is_prime'] == 1:
        if row['prime_expire']:
            try:
                expire_date = datetime.strptime(row['prime_expire'], "%Y-%m-%d %H:%M:%S")
                if datetime.now() > expire_date:
                    cursor.execute("UPDATE users SET is_prime = 0, prime_expire = NULL WHERE user_id = ?", (user_id,))
                    conn.commit()
                    conn.close()
                    return False
            except Exception:
                pass
        conn.close()
        return True
    conn.close()
    return False

def add_prime_days(user_id, days):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT prime_expire FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    now = datetime.now()
    if row and row['prime_expire']:
        try:
            current_expire = datetime.strptime(row['prime_expire'], "%Y-%m-%d %H:%M:%S")
            new_expire = (current_expire if current_expire > now else now) + timedelta(days=days)
        except Exception:
            new_expire = now + timedelta(days=days)
    else:
        new_expire = now + timedelta(days=days)
        
    expire_str = new_expire.strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("UPDATE users SET is_prime = 1, prime_expire = ? WHERE user_id = ?", (expire_str, user_id))
    conn.commit()
    conn.close()

def send_or_edit(chat_id, text, reply_markup=None, message_id=None, parse_mode="Markdown"):
    if message_id:
        try:
            bot.edit_message_text(text, chat_id, message_id, parse_mode=parse_mode, reply_markup=reply_markup)
            return
        except Exception:
            pass
    bot.send_message(chat_id, text, parse_mode=parse_mode, reply_markup=reply_markup)

# ==================== CRASH GUARD WORKER ====================
def is_process_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False

def crash_guard_worker():
    while True:
        try:
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM hosted_bots WHERE status = 'running'")
            running_bots = cursor.fetchall()
            
            for b in running_bots:
                pid = b['pid']
                bot_id = b['id']
                user_id = b['user_id']
                filepath = b['filepath']
                logpath = b['logpath']
                
                if os.path.exists(logpath) and os.path.getsize(logpath) > MAX_LOG_SIZE_MB * 1024 * 1024:
                    try:
                        with open(logpath, 'w', encoding='utf-8') as f:
                            f.write(f"--- [LOG RESET AT {datetime.now()}] ---\n")
                    except Exception:
                        pass

                is_alive = False
                if pid:
                    is_alive = is_process_alive(pid)
                
                if not is_alive:
                    if is_prime_user(user_id) and b['auto_guard'] == 1:
                        try:
                            log_file = open(logpath, 'a', encoding='utf-8')
                            log_file.write(f"\n--- [AUTO RESTART AT {datetime.now()}] ---\n")
                            log_file.flush()
                            
                            # Check if requirements need to be installed before restart
                            requirements = b.get('requirements', '')
                            if requirements:
                                modules = requirements.split(',') if requirements else []
                                install_modules(modules)
                            
                            proc = subprocess.Popen(
                                [sys.executable, "-u", filepath],
                                stdout=log_file,
                                stderr=log_file,
                                cwd=os.path.dirname(filepath)
                            )
                            log_file.close()
                            cursor.execute("UPDATE hosted_bots SET pid = ? WHERE id = ?", (proc.pid, bot_id))
                            conn.commit()
                        except Exception:
                            cursor.execute("UPDATE hosted_bots SET status = 'stopped', pid = NULL WHERE id = ?", (bot_id,))
                            conn.commit()
                    else:
                        cursor.execute("UPDATE hosted_bots SET status = 'stopped', pid = NULL WHERE id = ?", (bot_id,))
                        conn.commit()
            conn.close()
        except Exception:
            pass
        time.sleep(10)

guard_thread = threading.Thread(target=crash_guard_worker, daemon=True)
guard_thread.start()

# ==================== KEYBOARDS ====================
def main_menu_keyboard(user_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📤 Upload Bot (.py)", callback_data="upload_info"),
        types.InlineKeyboardButton("📱 My Hosted Bots", callback_data="my_bots")
    )
    markup.add(types.InlineKeyboardButton("💎 PRIME VIP ZONE 🌟", callback_data="prime_zone"))
    markup.add(
        types.InlineKeyboardButton("👥 Referral Program", callback_data="referral_info"),
        types.InlineKeyboardButton("🎟️ Redeem Coupon", callback_data="claim_code")
    )
    markup.add(
        types.InlineKeyboardButton("📊 Server Status", callback_data="server_stats"),
        types.InlineKeyboardButton("❓ Help & Guide", callback_data="help_guide")
    )
    markup.add(
        types.InlineKeyboardButton("📢 Official Channel", url=f"https://t.me/{CHANNEL_USERNAME}"),
        types.InlineKeyboardButton("📞 Admin Support", url=f"https://t.me/{ADMIN_USERNAME}")
    )
    if user_id == ADMIN_ID:
        markup.add(types.InlineKeyboardButton("⚙️ Admin Control Panel", callback_data="admin_panel"))
    return markup

def prime_zone_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("🛒 BUY PRIME VIP 🛒", callback_data="buy_prime"))
    markup.add(
        types.InlineKeyboardButton("⏳ Subscription Status", callback_data="prime_expire_check"),
        types.InlineKeyboardButton("🎁 Gift Prime to Friend", callback_data="gift_prime")
    )
    markup.add(
        types.InlineKeyboardButton("🎟️ Redeem Coupon", callback_data="claim_code"),
        types.InlineKeyboardButton("💳 Payment Info", callback_data="pay_info")
    )
    markup.add(types.InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu"))
    return markup

def admin_panel_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("💰 Change Price/Days", callback_data="admin_change_price"),
        types.InlineKeyboardButton("📲 Change UPI ID", callback_data="admin_change_upi")
    )
    markup.add(
        types.InlineKeyboardButton("📦 Change Bot Limits", callback_data="admin_change_limits"),
        types.InlineKeyboardButton("🔄 Reload Config", callback_data="admin_reload")
    )
    markup.add(types.InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu"))
    return markup

# ==================== COMMAND HANDLERS ====================
@bot.message_handler(commands=['start'])
def start_cmd(message):
    user_id = message.from_user.id
    ref_by = None
    
    text_args = message.text.split()
    if len(text_args) > 1 and text_args[1].startswith("ref_"):
        try:
            ref_by = int(text_args[1].replace("ref_", ""))
        except ValueError:
            pass

    register_user(user_id, ref_by)
    is_prime = is_prime_user(user_id)
    user_name = message.from_user.first_name or "User"

    badge = "👑 PRIME VIP MEMBER" if is_prime else "FREE STANDARD USER"
    limit_info = f"🚀 Hosting Limit: {config['prime_limit']} Bots" if is_prime else f"📦 Hosting Limit: {config['free_limit']} Bot"

    welcome_msg = (
        f"🎬 **Made by Xpiliot** 🎬\n"
        f"👑 **PRIME HOSTING SERVER v4.5** 👑\n\n"
        f"✨ **Welcome, {user_name}!**\n\n"
        f"👤 **User Profile Card:**\n"
        f" ├ 🏷️ **Name:** `{user_name}`\n"
        f" ├ 🆔 **User ID:** `{user_id}`\n"
        f" └ 💎 **Status:** **{badge}**\n\n"
        f"⚡ **Services:**\n"
        f" ├ {limit_info}\n"
        f" └ 🛡️ **Crash Guard:** {'24/7 Enabled' if is_prime else 'Prime Only'}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👇 **Select an option below:**"
    )
    bot.send_message(message.chat.id, welcome_msg, parse_mode="Markdown", reply_markup=main_menu_keyboard(user_id))

@bot.message_handler(content_types=['document'])
def handle_document(message):
    user_id = message.from_user.id
    register_user(user_id)
    
    if not message.document.file_name or not message.document.file_name.endswith('.py'):
        bot.reply_to(message, "❌ **Invalid File Format!** Please upload a `.py` Python script only.")
        return

    is_prime = is_prime_user(user_id)
    max_allowed = config['prime_limit'] if is_prime else config['free_limit']
    filename = message.document.file_name

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM hosted_bots WHERE user_id = ? AND filename = ?", (user_id, filename))
    existing_bot = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) as count FROM hosted_bots WHERE user_id = ?", (user_id,))
    current_count = cursor.fetchone()['count']

    if not existing_bot and current_count >= max_allowed:
        conn.close()
        bot.reply_to(message, f"⚠️ **Limit Reached!** You can host max {max_allowed} bot(s). Upgrade to Prime VIP for more.")
        return

    file_info = bot.get_file(message.document.file_id)
    downloaded_file = bot.download_file(file_info.file_path)

    user_dir = os.path.join(os.getcwd(), HOST_DIR, str(user_id))
    os.makedirs(user_dir, exist_ok=True)

    filepath = os.path.join(user_dir, filename)
    logpath = filepath + ".log"

    with open(filepath, 'wb') as new_file:
        new_file.write(downloaded_file)

    # 🔍 AUTO DETECT AND INSTALL REQUIREMENTS
    status_msg = bot.reply_to(message, "🔍 **Analyzing your bot script...**\nDetecting dependencies...")
    
    success_count, failed, modules = auto_install_requirements(filepath)
    
    # Save requirements to database
    req_str = ','.join(modules) if modules else ''
    
    if existing_bot:
        cursor.execute("UPDATE hosted_bots SET status = 'stopped', pid = NULL, requirements = ? WHERE id = ?", 
                       (req_str, existing_bot['id']))
    else:
        cursor.execute("INSERT INTO hosted_bots (user_id, filename, filepath, logpath, status, requirements) VALUES (?, ?, ?, ?, 'stopped', ?)", 
                       (user_id, filename, filepath, logpath, req_str))
    conn.commit()
    conn.close()

    # 📊 Create installation summary
    if modules:
        summary = f"📦 **Dependencies Detected:** {len(modules)}\n"
        summary += f"✅ **Installed:** {success_count}/{len(modules)}\n"
        if failed:
            summary += f"❌ **Failed:** {', '.join(failed)}\n"
        summary += f"\n💡 If some modules failed, you may need to install them manually."
    else:
        summary = "✅ No external dependencies detected."

    # Now start the bot automatically after installation
    # Get the bot ID
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM hosted_bots WHERE user_id = ? AND filename = ?", (user_id, filename))
    bot_data = cursor.fetchone()
    conn.close()

    # Auto-start the bot
    if bot_data:
        try:
            start_bot_action(message.chat.id, bot_data['id'], None)
            final_msg = (
                f"✅ **Bot uploaded and configured successfully!**\n\n"
                f"📄 **File:** `{filename}`\n"
                f"{summary}\n\n"
                f"🚀 **Bot is now running!**\n"
                f"📱 Click 'My Hosted Bots' to manage it."
            )
            bot.edit_message_text(final_msg, message.chat.id, status_msg.message_id, parse_mode="Markdown")
        except Exception as e:
            final_msg = (
                f"✅ **Bot uploaded successfully!**\n\n"
                f"📄 **File:** `{filename}`\n"
                f"{summary}\n\n"
                f"⚠️ **Auto-start failed.** Please start it manually from 'My Hosted Bots'."
            )
            bot.edit_message_text(final_msg, message.chat.id, status_msg.message_id, parse_mode="Markdown")
    else:
        final_msg = (
            f"✅ **Bot uploaded successfully!**\n\n"
            f"📄 **File:** `{filename}`\n"
            f"{summary}\n\n"
            f"📱 Click 'My Hosted Bots' to start it."
        )
        bot.edit_message_text(final_msg, message.chat.id, status_msg.message_id, parse_mode="Markdown")

# ==================== CALLBACK HANDLER ====================
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass

    user_id = call.from_user.id
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    if call.data == "main_menu":
        send_or_edit(chat_id, "🏠 **Main Navigation Menu:**", main_menu_keyboard(user_id), msg_id)

    elif call.data == "prime_zone":
        status = "👑 PRIME VIP MEMBER" if is_prime_user(user_id) else "FREE PLAN USER"
        msg = (
            f"👑 **PRIME VIP ZONE** 👑\n"
            f"🎬 *Made by Xpiliot*\n"
            f"━━━━━━━━━━━━━━━━━━━\n"
            f"👤 **Your Status:** {status}\n\n"
            f"🔥 **Prime Features:**\n"
            f" ├ 🚀 Host up to {config['prime_limit']} Bots\n"
            f" ├ ⚡ High Priority Execution\n"
            f" ├ 🛡️ Auto Crash Guard (Auto-restart)\n"
            f" ├ 🔧 Auto Module Installer\n"
            f" └ 🎧 VIP Support\n\n"
            f"💰 **Price:** ₹{config['price_amount']} / {config['price_days']} Days"
        )
        send_or_edit(chat_id, msg, prime_zone_keyboard(), msg_id)

    elif call.data == "buy_prime":
        pay_msg = (
            f"🛒 **BUY PRIME VIP MEMBERSHIP**\n"
            f"━━━━━━━━━━━━━━━━━━━\n"
            f"📲 **UPI ID:** `{config['upi_id']}`\n"
            f"💰 **Amount:** ₹{config['price_amount']} for {config['price_days']} Days\n\n"
            f"📌 **Steps:**\n"
            f"1️⃣ **Scan the QR Code** below with GPay/PhonePe/Paytm\n"
            f"2️⃣ **Amount ₹{config['price_amount']} will auto-fill.**\n"
            f"3️⃣ Complete the payment.\n"
            f"4️⃣ After payment, send your **Transaction ID** to admin for manual verification.\n\n"
            f"⚠️ *QR will auto-refresh in 2 minutes.*"
        )
        try:
            upi_string = f"upi://pay?pa={config['upi_id']}&pn=XpiliotHosting&am={config['price_amount']}&cu=INR"
            qr = qrcode.QRCode(box_size=10, border=4)
            qr.add_data(upi_string)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            
            qr_img_path = f"qr_{user_id}_{int(time.time())}.png"
            img.save(qr_img_path)
            
            with open(qr_img_path, 'rb') as photo:
                bot.send_photo(chat_id, photo, caption=pay_msg, parse_mode="Markdown")
            
            def delete_qr_after():
                time.sleep(120)
                if os.path.exists(qr_img_path):
                    os.remove(qr_img_path)
            threading.Thread(target=delete_qr_after, daemon=True).start()

        except Exception as e:
            bot.send_message(chat_id, f"❌ QR generation failed. Error: {str(e)}")

        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("💬 Send TrxID to Admin", url=f"https://t.me/{ADMIN_USERNAME}"))
        markup.add(types.InlineKeyboardButton("🔙 Back to Prime Zone", callback_data="prime_zone"))
        bot.send_message(chat_id, "👆 Scan the QR above to pay.", reply_markup=markup)

    elif call.data == "pay_info":
        pay_msg = (
            f"💳 **Manual Payment Info**\n"
            f"━━━━━━━━━━━━━━━━━━━\n"
            f"📲 **UPI ID:** `{config['upi_id']}`\n"
            f"💰 **Amount:** ₹{config['price_amount']}\n\n"
            f"📌 **Steps (Manual):**\n"
            f"1️⃣ Pay to `{config['upi_id']}` via GPay / PhonePe / Paytm\n"
            f"2️⃣ Copy your **Transaction ID (TrxID)**\n"
            f"3️⃣ Send **TrxID + your Telegram ID** to admin for verification\n\n"
            f"📞 **Admin:** @{ADMIN_USERNAME}"
        )
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("💬 Send TrxID to Admin", url=f"https://t.me/{ADMIN_USERNAME}"))
        markup.add(types.InlineKeyboardButton("🔙 Back to Prime Zone", callback_data="prime_zone"))
        send_or_edit(chat_id, pay_msg, markup, msg_id)

    elif call.data == "prime_expire_check":
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT prime_expire FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()

        if is_prime_user(user_id):
            expire_str = row['prime_expire'] if row and row['prime_expire'] else "Unlimited (Admin)"
            msg = f"🌟 **Your Prime VIP is Active!**\n⏳ **Expires on:** `{expire_str}`"
        else:
            msg = "❌ **You do not have an active Prime VIP subscription.**"
        
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 Back to Prime Zone", callback_data="prime_zone"))
        send_or_edit(chat_id, msg, markup, msg_id)

    elif call.data == "gift_prime":
        if not is_prime_user(user_id):
            bot.send_message(chat_id, "❌ Only Prime VIP members can gift access!")
            return
        m = bot.send_message(chat_id, "🎁 **Enter target user's Numeric Telegram ID:**")
        bot.register_next_step_handler(m, process_gift_prime)

    elif call.data == "upload_info":
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu"))
        send_or_edit(chat_id, "📥 **Please send your `.py` Python file directly into this chat.**\n\n⚡ **Auto Features:**\n✅ Auto-detect imports\n✅ Auto-install dependencies\n✅ Auto-start after installation", markup, msg_id)

    elif call.data == "referral_info":
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT referral_count FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        ref_count = row['referral_count'] if row else 0
        conn.close()

        ref_link = f"https://t.me/{BOT_USERNAME}?start=ref_{user_id}"
        msg = (
            f"👥 **Referral Program**\n"
            f"━━━━━━━━━━━━━━━━━━━\n"
            f"Invite friends to get FREE Prime VIP!\n\n"
            f"🔗 **Your Link:**\n`{ref_link}`\n\n"
            f"📊 **Referrals:** `{ref_count}` user(s)\n"
            f"🎁 **Reward:** 1 day FREE Prime VIP per 3 invites."
        )
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu"))
        send_or_edit(chat_id, msg, markup, msg_id)

    elif call.data == "server_stats":
        cpu_info = "Not Available (Android)"
        ram_info = "Not Available (Android)"
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as total FROM hosted_bots")
        total_bots = cursor.fetchone()['total']
        cursor.execute("SELECT COUNT(*) as running FROM hosted_bots WHERE status='running'")
        running_bots = cursor.fetchone()['running']
        conn.close()

        msg = (
            f"🖥️ **Server Real-time Status**\n"
            f"━━━━━━━━━━━━━━━━━━━\n"
            f"🧠 **CPU:** `{cpu_info}` | 💾 **RAM:** `{ram_info}`\n"
            f"🤖 **Total Bots:** `{total_bots}`\n"
            f"🟢 **Running Bots:** `{running_bots}`"
        )
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔄 Refresh Status", callback_data="server_stats"))
        markup.add(types.InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu"))
        send_or_edit(chat_id, msg, markup, msg_id)

    elif call.data == "help_guide":
        help_msg = (
            f"❓ **Help & Guide**\n\n"
            f"1️⃣ Upload `.py` file.\n"
            f"2️⃣ System auto-detects dependencies.\n"
            f"3️⃣ Auto-installs required modules.\n"
            f"4️⃣ Bot auto-starts after installation.\n"
            f"5️⃣ Go to **My Hosted Bots** to manage.\n"
            f"6️⃣ Check **Live Logs** if errors occur."
        )
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu"))
        send_or_edit(chat_id, help_msg, markup, msg_id)

    elif call.data == "claim_code":
        m = bot.send_message(chat_id, "🎟️ **Enter your Prime Coupon Code:**")
        bot.register_next_step_handler(m, process_claim_code)

    # ==================== DYNAMIC ADMIN PANEL ACTIONS ====================
    elif call.data == "admin_panel":
        if user_id != ADMIN_ID: return
        msg = (
            f"⚙️ **ADMIN CONTROL PANEL** ⚙️\n"
            f"━━━━━━━━━━━━━━━━━━━\n"
            f"🛠️ **Current Settings:**\n"
            f"💰 Price: ₹{config['price_amount']} / {config['price_days']} Days\n"
            f"📲 UPI ID: `{config['upi_id']}`\n"
            f"📦 Free Limit: {config['free_limit']} | 👑 Prime Limit: {config['prime_limit']}\n\n"
            f"👇 **Select an option to change:**"
        )
        send_or_edit(chat_id, msg, admin_panel_keyboard(), msg_id)

    elif call.data == "admin_change_price":
        if user_id != ADMIN_ID: return
        m = bot.send_message(chat_id, "✏️ **Enter new Price Amount (Numbers only):**\n*(Example: `149`)*")
        bot.register_next_step_handler(m, process_admin_set_price)

    elif call.data == "admin_change_upi":
        if user_id != ADMIN_ID: return
        m = bot.send_message(chat_id, "✏️ **Enter new UPI ID:**\n*(Example: `yourname@paytm`)*")
        bot.register_next_step_handler(m, process_admin_set_upi)

    elif call.data == "admin_change_limits":
        if user_id != ADMIN_ID: return
        m = bot.send_message(chat_id, "✏️ **Enter new limits (Free, Prime):**\n*(Example: `3, 10`)*\n-> Free limit 3, Prime limit 10")
        bot.register_next_step_handler(m, process_admin_set_limits)

    elif call.data == "admin_reload":
        if user_id != ADMIN_ID: return
        load_config()
        bot.send_message(chat_id, "✅ **Configuration Reloaded Successfully!**")

    elif call.data == "my_bots":
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM hosted_bots WHERE user_id = ?", (user_id,))
        bots = cursor.fetchall()
        conn.close()

        if not bots:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu"))
            send_or_edit(chat_id, "❌ **No uploaded bots found.**", markup, msg_id)
            return

        markup = types.InlineKeyboardMarkup()
        for b in bots:
            icon = "🟢" if (b['status'] == 'running' and b['pid'] and is_process_alive(b['pid'])) else "🔴"
            markup.add(types.InlineKeyboardButton(f"{icon} {b['filename']}", callback_data=f"manage_{b['id']}"))
        
        markup.add(types.InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu"))
        send_or_edit(chat_id, "⚙️ **Select a bot to manage:**", markup, msg_id)

    elif call.data.startswith("manage_"):
        bot_id = int(call.data.split("_")[1])
        render_bot_control(chat_id, bot_id, msg_id)

    elif call.data.startswith("startbot_"):
        bot_id = int(call.data.split("_")[1])
        start_bot_action(chat_id, bot_id, msg_id)

    elif call.data.startswith("stopbot_"):
        bot_id = int(call.data.split("_")[1])
        stop_bot_action(chat_id, bot_id, msg_id)

    elif call.data.startswith("logbot_"):
        bot_id = int(call.data.split("_")[1])
        show_logs_action(chat_id, bot_id, msg_id)

    elif call.data.startswith("clearlog_"):
        bot_id = int(call.data.split("_")[1])
        clear_logs_action(chat_id, bot_id, msg_id)

    elif call.data.startswith("piplist_"):
        bot_id = int(call.data.split("_")[1])
        show_pip_action(chat_id, bot_id, msg_id)

    elif call.data.startswith("delbot_"):
        bot_id = int(call.data.split("_")[1])
        delete_bot_action(chat_id, bot_id, msg_id)

# ==================== ADMIN STEP PROCESSORS ====================
def process_admin_set_price(message):
    if message.from_user.id != ADMIN_ID: return
    try:
        val = int(message.text.strip())
        conn = get_db()
        conn.execute("UPDATE config SET value = ? WHERE key = 'price_amount'", (str(val),))
        conn.commit()
        conn.close()
        load_config()
        bot.reply_to(message, f"✅ **Price changed to ₹{val} successfully!**")
    except ValueError:
        bot.reply_to(message, "❌ **Invalid number!** Please send only digits.")

def process_admin_set_upi(message):
    if message.from_user.id != ADMIN_ID: return
    val = message.text.strip()
    if "@" not in val:
        bot.reply_to(message, "❌ **Invalid UPI ID!** It must contain '@' (e.g., name@upi).")
        return
    conn = get_db()
    conn.execute("UPDATE config SET value = ? WHERE key = 'upi_id'", (val,))
    conn.commit()
    conn.close()
    load_config()
    bot.reply_to(message, f"✅ **UPI ID changed to `{val}` successfully!**", parse_mode="Markdown")

def process_admin_set_limits(message):
    if message.from_user.id != ADMIN_ID: return
    try:
        parts = message.text.strip().split(",")
        if len(parts) != 2:
            raise ValueError
        free = int(parts[0].strip())
        prime = int(parts[1].strip())
        
        conn = get_db()
        conn.execute("UPDATE config SET value = ? WHERE key = 'free_limit'", (str(free),))
        conn.execute("UPDATE config SET value = ? WHERE key = 'prime_limit'", (str(prime),))
        conn.commit()
        conn.close()
        load_config()
        bot.reply_to(message, f"✅ **Limits Updated!**\n📦 Free: {free} | 👑 Prime: {prime}")
    except Exception:
        bot.reply_to(message, "❌ **Invalid format!** Use: `FreeLimit, PrimeLimit`\nExample: `3, 10`")

# ==================== BOT CONTROL ACTIONS ====================
def render_bot_control(chat_id, bot_id, msg_id=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM hosted_bots WHERE id = ?", (bot_id,))
    b = cursor.fetchone()
    conn.close()

    if not b:
        bot.send_message(chat_id, "❌ Bot process not found.")
        return

    is_running = False
    if b['status'] == 'running' and b['pid'] and is_process_alive(b['pid']):
        is_running = True

    status_icon = "🟢 Running" if is_running else "🔴 Stopped"
    
    # Show requirements if available
    req_info = ""
    if b['requirements']:
        reqs = b['requirements'].split(',')
        req_info = f"\n📦 **Deps:** {', '.join(reqs[:3])}{'...' if len(reqs) > 3 else ''}"

    msg = (
        f"🤖 **Bot Control Panel**\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"📄 **File:** `{b['filename']}`\n"
        f"📊 **Status:** {status_icon}\n"
        f"🆔 **PID:** `{b['pid'] if is_running else 'N/A'}`\n"
        f"{req_info}\n"
        f"━━━━━━━━━━━━━━━━━━━"
    )

    markup = types.InlineKeyboardMarkup(row_width=2)
    if is_running:
        markup.add(types.InlineKeyboardButton("🛑 Stop Bot", callback_data=f"stopbot_{b['id']}"))
    else:
        markup.add(types.InlineKeyboardButton("▶️ Start Bot", callback_data=f"startbot_{b['id']}"))

    markup.add(
        types.InlineKeyboardButton("📜 Live Logs", callback_data=f"logbot_{b['id']}"),
        types.InlineKeyboardButton("🧹 Clear Logs", callback_data=f"clearlog_{b['id']}")
    )
    markup.add(
        types.InlineKeyboardButton("📋 Pip Packages", callback_data=f"piplist_{b['id']}"),
        types.InlineKeyboardButton("🔄 Refresh Panel", callback_data=f"manage_{b['id']}")
    )
    markup.add(types.InlineKeyboardButton("🗑️ Delete Bot", callback_data=f"delbot_{b['id']}"))
    markup.add(types.InlineKeyboardButton("🔙 My Hosted Bots", callback_data="my_bots"))

    send_or_edit(chat_id, msg, markup, msg_id)

def start_bot_action(chat_id, bot_id, msg_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM hosted_bots WHERE id = ?", (bot_id,))
    b = cursor.fetchone()

    if b and (not b['pid'] or not is_process_alive(b['pid'])):
        try:
            # Check and install requirements if needed
            requirements = b.get('requirements', '')
            if requirements:
                modules = requirements.split(',') if requirements else []
                if modules:
                    bot.send_message(chat_id, f"📦 **Installing dependencies:** {', '.join(modules)}")
                    success_count, failed = install_modules(modules)
                    if failed:
                        bot.send_message(chat_id, f"⚠️ **Some modules failed:** {', '.join(failed)}")
            
            log_file = open(b['logpath'], 'a', encoding='utf-8')
            log_file.write(f"\n--- [STARTED AT {datetime.now()}] ---\n")
            log_file.flush()
            
            process = subprocess.Popen(
                [sys.executable, "-u", b['filepath']],
                stdout=log_file,
                stderr=log_file,
                cwd=os.path.dirname(b['filepath'])
            )
            log_file.close()
            cursor.execute("UPDATE hosted_bots SET status = 'running', pid = ? WHERE id = ?", (process.pid, bot_id))
            conn.commit()
        except Exception as e:
            bot.send_message(chat_id, f"❌ **Error starting bot:** `{str(e)}`")
    conn.close()
    render_bot_control(chat_id, bot_id, msg_id)

def stop_bot_action(chat_id, bot_id, msg_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM hosted_bots WHERE id = ?", (bot_id,))
    b = cursor.fetchone()

    if b and b['pid']:
        try:
            if is_process_alive(b['pid']):
                os.kill(b['pid'], 9)
        except Exception:
            pass

    cursor.execute("UPDATE hosted_bots SET status = 'stopped', pid = NULL WHERE id = ?", (bot_id,))
    conn.commit()
    conn.close()
    render_bot_control(chat_id, bot_id, msg_id)

def show_logs_action(chat_id, bot_id, msg_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM hosted_bots WHERE id = ?", (bot_id,))
    b = cursor.fetchone()
    conn.close()

    if not b or not os.path.exists(b['logpath']):
        bot.send_message(chat_id, "❌ Log file missing.")
        return

    try:
        with open(b['logpath'], 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            last_lines = "".join(lines[-35:])
            
        if not last_lines.strip():
            last_lines = "No logs recorded yet."

        msg = f"📜 **Live Logs for `{b['filename']}`:**\n```\n{last_lines[:3500]}\n```"
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("🔄 Refresh Logs", callback_data=f"logbot_{bot_id}"),
            types.InlineKeyboardButton("🧹 Clear Logs", callback_data=f"clearlog_{bot_id}")
        )
        markup.add(types.InlineKeyboardButton("🔙 Back to Management", callback_data=f"manage_{bot_id}"))
        send_or_edit(chat_id, msg, markup, msg_id)
    except Exception as e:
        bot.send_message(chat_id, f"❌ Error: `{str(e)}`")

def clear_logs_action(chat_id, bot_id, msg_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT logpath FROM hosted_bots WHERE id = ?", (bot_id,))
    b = cursor.fetchone()
    conn.close()

    if b and os.path.exists(b['logpath']):
        try:
            with open(b['logpath'], 'w', encoding='utf-8') as f:
                f.write("")
        except Exception:
            pass
    show_logs_action(chat_id, bot_id, msg_id)

def show_pip_action(chat_id, bot_id, msg_id):
    try:
        res = subprocess.run([sys.executable, "-m", "pip", "list"], capture_output=True, text=True)
        packages = res.stdout[:3000]
        msg = f"📋 **Installed Python Packages:**\n```\n{packages}\n```"
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 Back to Management", callback_data=f"manage_{bot_id}"))
        send_or_edit(chat_id, msg, markup, msg_id)
    except Exception as e:
        bot.send_message(chat_id, f"❌ Error: `{str(e)}`")

def delete_bot_action(chat_id, bot_id, msg_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT filepath, logpath, pid FROM hosted_bots WHERE id = ?", (bot_id,))
    b = cursor.fetchone()

    if b:
        if b['pid'] and is_process_alive(b['pid']):
            try:
                os.kill(b['pid'], 9)
            except Exception:
                pass
        if os.path.exists(b['filepath']): 
            try: os.remove(b['filepath'])
            except Exception: pass
        if os.path.exists(b['logpath']): 
            try: os.remove(b['logpath'])
            except Exception: pass

    cursor.execute("DELETE FROM hosted_bots WHERE id = ?", (bot_id,))
    conn.commit()
    conn.close()

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔙 My Hosted Bots", callback_data="my_bots"))
    send_or_edit(chat_id, "🗑️ **Bot script and logs deleted successfully.**", markup, msg_id)

# ==================== USER STEP PROCESSORS ====================
def process_claim_code(message):
    if not message.text:
        bot.reply_to(message, "❌ **Invalid input!** Please send text coupon code.")
        return
    code_input = message.text.strip()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM prime_codes WHERE code = ?", (code_input,))
    row = cursor.fetchone()

    if row:
        add_prime_days(message.from_user.id, row['days'])
        cursor.execute("DELETE FROM prime_codes WHERE code = ?", (code_input,))
        conn.commit()
        bot.reply_to(message, f"🎉 **Activated {row['days']} days of Prime VIP!**")
    else:
        bot.reply_to(message, "❌ **Invalid code!**")
    conn.close()

def process_gift_prime(message):
    if not message.text or not message.text.isdigit():
        bot.reply_to(message, "❌ **Invalid Telegram Numeric ID.**")
        return
    try:
        friend_id = int(message.text.strip())
        add_prime_days(friend_id, 7)
        bot.reply_to(message, f"🎁 **Gifted 7 days Prime VIP to `{friend_id}`!**")
    except Exception:
        bot.reply_to(message, "❌ **An error occurred.**")

@bot.message_handler(commands=['genkey'])
def gen_key_cmd(message):
    if message.from_user.id != ADMIN_ID: return
    try:
        days = int(message.text.split()[1])
    except Exception:
        days = 30
    code = "PRIME-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO prime_codes (code, days) VALUES (?, ?)", (code, days))
    conn.commit()
    conn.close()
    bot.reply_to(message, f"🎟️ **Prime Code Generated:**\n`{code}` ({days} Days)", parse_mode="Markdown")

# ==================== HIGH PERFORMANCE POLLING ====================
if __name__ == '__main__':
    print("🎬 Made by Xpiliot")
    print("⚡ Ultra-Fast Prime Hosting Server v4.5 Running...")
    print("🔄 Auto Module Installer Enabled")
    print(f"✅ Bot Username: @{BOT_USERNAME}")
    print(f"✅ Admin ID: {ADMIN_ID}")
    print(f"✅ UPI ID: {config['upi_id']}")
    print(f"✅ Price: ₹{config['price_amount']} / {config['price_days']} Days")
    
    bot.infinity_polling(
        skip_pending=True,
        timeout=10,
        long_polling_timeout=5
    )