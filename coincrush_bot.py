"""
COINCRUSH BOT - Where Desire Meets Reward
Complete deployable Telegram bot for creator monetization
Single file: SQLite + PesaPal + Adstera + 3-tier system
Deploy: Upload to Render, set Start Command: python coincrush_bot.py
Packages: python-telegram-bot==20.7, apscheduler
"""

import os
import sqlite3
import uuid
import random
import logging
from datetime import datetime, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# ==================== CONFIG ====================
BOT_TOKEN = "8834396138:AAFvBz6UWYDccc-K31B6xzI0-eyPb3vs4-s"
PESAPAL_CONSUMER_KEY = "ctyviU4EJKv2p5ZlxjjPSz7PEs/QO4/K"
PESAPAL_CONSUMER_SECRET = "1m0Owe9h932HKUw+LtZDG3mFtvo="
PESAPAL_BASE_URL = "https://pay.pesapal.com/v3"
ADMIN_MOBILE_MONEY = "0705196971"
ADMIN_USER_ID = None

AD_LINKS = {
    "ad1": {"name": "Exclusive Deals", "url": "https://directoryeditorweep.com/pi31sf0t?key=cdf3f579c3aaabe3d215813fbd6b3c4f", "reward": 1.0},
    "ad2": {"name": "Premium Access", "url": "https://directoryeditorweep.com/bcmvap15xu?key=2c8856c8e1d6fd69fc69412080335fa9", "reward": 1.0}
}

CREATOR_ACTIVATION_PRICE = 1000
PREMIUM_WEEKLY_PRICE = 2000
PREMIUM_MONTHLY_PRICE = 5000

CONTENT_PRICES = {"pic": 0.5, "pic_album": 2, "vid": 1.5, "vid_long": 5, "chat": 2}
CREATOR_EARN_PERCENT = 0.75
PLATFORM_FEE_PERCENT = 0.25

STAR_LEVELS = {
    1: "Newbie", 2: "Rising Star", 3: "Shining Star", 4: "Bright Star", 5: "Super Star",
    6: "Mega Star", 7: "Ultra Star", 8: "Hyper Star", 9: "Legend", 10: "Icon"
}

COIN_PACKAGES = [
    {"id": 1, "name": "Starter", "coins": 5, "price_ugx": 4000, "bonus": 0},
    {"id": 2, "name": "Romantic", "coins": 10, "price_ugx": 7000, "bonus": 2, "popular": True},
    {"id": 3, "name": "Love Bird", "coins": 25, "price_ugx": 15000, "bonus": 7, "best_value": True},
]

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)
DB_PATH = "coincrush.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, last_name TEXT,
        tier TEXT DEFAULT 'browser', tier_expires TIMESTAMP, coins_balance REAL DEFAULT 0,
        total_spent REAL DEFAULT 0, mobile_money_number TEXT, referral_code TEXT UNIQUE,
        referred_by INTEGER, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        is_banned INTEGER DEFAULT 0, last_active TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS creators (
        user_id INTEGER PRIMARY KEY, display_name TEXT, bio TEXT, star_level INTEGER DEFAULT 1,
        total_views INTEGER DEFAULT 0, total_likes INTEGER DEFAULT 0, total_unlocks INTEGER DEFAULT 0,
        total_earned REAL DEFAULT 0, withdrawn_amount REAL DEFAULT 0, is_active INTEGER DEFAULT 1,
        activation_paid INTEGER DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS content (
        id INTEGER PRIMARY KEY AUTOINCREMENT, creator_id INTEGER, content_type TEXT,
        file_id TEXT, caption TEXT, price_coins REAL, preview_file_id TEXT,
        total_views INTEGER DEFAULT 0, total_likes INTEGER DEFAULT 0, total_unlocks INTEGER DEFAULT 0,
        is_active INTEGER DEFAULT 1, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS unlocks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, content_id INTEGER, viewer_id INTEGER,
        price_paid REAL, creator_earn REAL, platform_fee REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, type TEXT, amount REAL,
        description TEXT, related_id INTEGER, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS ad_clicks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, ad_key TEXT, token TEXT UNIQUE,
        clicked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, verified_at TIMESTAMP, reward_coins REAL,
        status TEXT DEFAULT 'pending')""")
    c.execute("""CREATE TABLE IF NOT EXISTS withdrawals (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, amount_ugx INTEGER,
        mobile_money_number TEXT, status TEXT DEFAULT 'pending',
        requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, processed_at TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS active_chats (
        user1_id INTEGER PRIMARY KEY, user2_id INTEGER NOT NULL,
        started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, is_paid INTEGER DEFAULT 0, expires_at TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS waiting_queue (
        user_id INTEGER PRIMARY KEY, joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    conn.commit()
    conn.close()
    logger.info("Database initialized!")

class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row
    def close(self):
        self.conn.close()
    def get_user(self, user_id):
        c = self.conn.cursor()
        c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = c.fetchone()
        return dict(row) if row else None
    def create_user(self, user_id, username, first_name, last_name=None, referred_by=None):
        c = self.conn.cursor()
        referral_code = f"ref{user_id}{uuid.uuid4().hex[:6]}"
        c.execute("INSERT OR IGNORE INTO users (user_id, username, first_name, last_name, referral_code, referred_by) VALUES (?, ?, ?, ?, ?, ?)",
                  (user_id, username, first_name, last_name, referral_code, referred_by))
        self.conn.commit()
    def update_user_tier(self, user_id, tier, expires=None):
        c = self.conn.cursor()
        c.execute("UPDATE users SET tier = ?, tier_expires = ? WHERE user_id = ?", (tier, expires, user_id))
        self.conn.commit()
    def get_creator(self, user_id):
        c = self.conn.cursor()
        c.execute("SELECT * FROM creators WHERE user_id = ?", (user_id,))
        row = c.fetchone()
        return dict(row) if row else None
    def create_creator(self, user_id, display_name, bio=""):
        c = self.conn.cursor()
        c.execute("INSERT OR REPLACE INTO creators (user_id, display_name, bio, activation_paid, is_active) VALUES (?, ?, ?, 1, 1)",
                  (user_id, display_name, bio))
        self.conn.commit()
    def get_creators(self, limit=50):
        c = self.conn.cursor()
        c.execute("SELECT c.*, u.username, u.first_name FROM creators c JOIN users u ON c.user_id = u.user_id WHERE c.is_active = 1 AND u.is_banned = 0 ORDER BY c.total_unlocks DESC, c.star_level DESC LIMIT ?", (limit,))
        return [dict(row) for row in c.fetchall()]
    def get_content(self, content_id):
        c = self.conn.cursor()
        c.execute("SELECT * FROM content WHERE id = ?", (content_id,))
        row = c.fetchone()
        return dict(row) if row else None
    def get_creator_content(self, creator_id):
        c = self.conn.cursor()
        c.execute("SELECT * FROM content WHERE creator_id = ? AND is_active = 1 ORDER BY created_at DESC", (creator_id,))
        return [dict(row) for row in c.fetchall()]
    def add_content(self, creator_id, content_type, file_id, caption, price_coins, preview_file_id=None):
        c = self.conn.cursor()
        c.execute("INSERT INTO content (creator_id, content_type, file_id, caption, price_coins, preview_file_id) VALUES (?, ?, ?, ?, ?, ?)",
                  (creator_id, content_type, file_id, caption, price_coins, preview_file_id))
        self.conn.commit()
        return c.lastrowid
    def increment_content_views(self, content_id):
        c = self.conn.cursor()
        c.execute("UPDATE content SET total_views = total_views + 1 WHERE id = ?", (content_id,))
        self.conn.commit()
    def add_unlock(self, content_id, viewer_id, price_paid, creator_earn, platform_fee):
        c = self.conn.cursor()
        c.execute("INSERT INTO unlocks (content_id, viewer_id, price_paid, creator_earn, platform_fee) VALUES (?, ?, ?, ?, ?)",
                  (content_id, viewer_id, price_paid, creator_earn, platform_fee))
        c.execute("UPDATE content SET total_unlocks = total_unlocks + 1 WHERE id = ?", (content_id,))
        c.execute("UPDATE creators SET total_unlocks = total_unlocks + 1, total_earned = total_earned + ? WHERE user_id = (SELECT creator_id FROM content WHERE id = ?)",
                  (creator_earn, content_id))
        self.conn.commit()
    def add_coins(self, user_id, amount, transaction_type, description=""):
        c = self.conn.cursor()
        c.execute("UPDATE users SET coins_balance = coins_balance + ? WHERE user_id = ?", (amount, user_id))
        c.execute("INSERT INTO transactions (user_id, type, amount, description) VALUES (?, ?, ?, ?)",
                  (user_id, transaction_type, amount, description))
        self.conn.commit()
    def deduct_coins(self, user_id, amount, transaction_type, description=""):
        c = self.conn.cursor()
        c.execute("UPDATE users SET coins_balance = coins_balance - ? WHERE user_id = ?", (amount, user_id))
        c.execute("INSERT INTO transactions (user_id, type, amount, description) VALUES (?, ?, ?, ?)",
                  (user_id, transaction_type, -amount, description))
        self.conn.commit()
    def get_coins_balance(self, user_id):
        c = self.conn.cursor()
        c.execute("SELECT coins_balance FROM users WHERE user_id = ?", (user_id,))
        row = c.fetchone()
        return row[0] if row else 0
    def add_ad_click(self, user_id, ad_key, token):
        c = self.conn.cursor()
        reward = AD_LINKS.get(ad_key, {}).get("reward", 1.0)
        c.execute("INSERT INTO ad_clicks (user_id, ad_key, token, reward_coins) VALUES (?, ?, ?, ?)",
                  (user_id, ad_key, token, reward))
        self.conn.commit()
        return c.lastrowid
    def get_ad_click(self, token):
        c = self.conn.cursor()
        c.execute("SELECT * FROM ad_clicks WHERE token = ?", (token,))
        row = c.fetchone()
        return dict(row) if row else None
    def verify_ad_click(self, token):
        c = self.conn.cursor()
        c.execute("UPDATE ad_clicks SET status = 'verified', verified_at = CURRENT_TIMESTAMP WHERE token = ?", (token,))
        self.conn.commit()
    def get_active_chat(self, user_id):
        c = self.conn.cursor()
        c.execute("SELECT user2_id FROM active_chats WHERE user1_id = ?", (user_id,))
        row = c.fetchone()
        return row[0] if row else None
    def create_chat(self, user1_id, user2_id):
        c = self.conn.cursor()
        expires = datetime.now() + timedelta(minutes=30)
        c.execute("INSERT OR REPLACE INTO active_chats (user1_id, user2_id, expires_at) VALUES (?, ?, ?)", (user1_id, user2_id, expires))
        c.execute("INSERT OR REPLACE INTO active_chats (user1_id, user2_id, expires_at) VALUES (?, ?, ?)", (user2_id, user1_id, expires))
        self.conn.commit()
    def end_chat(self, user_id):
        c = self.conn.cursor()
        partner = self.get_active_chat(user_id)
        if partner:
            c.execute("DELETE FROM active_chats WHERE user1_id = ? OR user1_id = ?", (user_id, partner))
            self.conn.commit()
        return partner
    def add_to_queue(self, user_id):
        c = self.conn.cursor()
        c.execute("INSERT OR REPLACE INTO waiting_queue (user_id) VALUES (?)", (user_id,))
        self.conn.commit()
    def remove_from_queue(self, user_id):
        c = self.conn.cursor()
        c.execute("DELETE FROM waiting_queue WHERE user_id = ?", (user_id,))
        self.conn.commit()
    def get_queue_match(self, user_id):
        c = self.conn.cursor()
        c.execute("SELECT user_id FROM waiting_queue WHERE user_id != ? ORDER BY joined_at LIMIT 1", (user_id,))
        row = c.fetchone()
        return row[0] if row else None
    def get_stats(self):
        c = self.conn.cursor()
        stats = {}
        c.execute("SELECT COUNT(*) FROM users"); stats["total_users"] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM creators WHERE is_active = 1"); stats["active_creators"] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM content WHERE is_active = 1"); stats["total_content"] = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM unlocks"); stats["total_unlocks"] = c.fetchone()[0]
        c.execute("SELECT SUM(platform_fee) FROM unlocks"); result = c.fetchone()[0]; stats["platform_revenue"] = result if result else 0
        c.execute("SELECT COUNT(*) FROM withdrawals WHERE status = 'pending'"); stats["pending_withdrawals"] = c.fetchone()[0]
        return stats

def main_menu_keyboard(tier="browser"):
    buttons = []
    if tier == "browser":
        buttons = [
            [InlineKeyboardButton("Browse Creators", callback_data="browse_creators")],
            [InlineKeyboardButton("Upgrade to Fan", callback_data="upgrade_fan")],
            [InlineKeyboardButton("Become Creator", callback_data="become_creator")],
            [InlineKeyboardButton("My Wallet", callback_data="my_wallet")],
        ]
    elif tier == "premium":
        buttons = [
            [InlineKeyboardButton("Browse Creators", callback_data="browse_creators")],
            [InlineKeyboardButton("Find Match", callback_data="find_match")],
            [InlineKeyboardButton("My Wallet", callback_data="my_wallet")],
            [InlineKeyboardButton("Settings", callback_data="settings")],
        ]
    elif tier == "creator":
        buttons = [
            [InlineKeyboardButton("Browse Creators", callback_data="browse_creators")],
            [InlineKeyboardButton("Find Match", callback_data="find_match")],
            [InlineKeyboardButton("Upload Content", callback_data="upload_content")],
            [InlineKeyboardButton("Creator Dashboard", callback_data="creator_dashboard")],
            [InlineKeyboardButton("My Wallet", callback_data="my_wallet")],
            [InlineKeyboardButton("Settings", callback_data="settings")],
        ]
    return InlineKeyboardMarkup(buttons)

def tier_selection_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Browser - Free", callback_data="tier_browser")],
        [InlineKeyboardButton("Fan - 2,000 UGX/week", callback_data="tier_premium")],
        [InlineKeyboardButton("Creator - 1,000 UGX once", callback_data="tier_creator")],
    ])

def content_type_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Photo - 500 UGX", callback_data="content_pic")],
        [InlineKeyboardButton("Photo Album - 2,000 UGX", callback_data="content_pic_album")],
        [InlineKeyboardButton("Short Video - 1,500 UGX", callback_data="content_vid")],
        [InlineKeyboardButton("Long Video - 5,000 UGX", callback_data="content_vid_long")],
        [InlineKeyboardButton("Chat Session - 2,000 UGX/30min", callback_data="content_chat")],
        [InlineKeyboardButton("Back", callback_data="creator_dashboard")],
    ])

def earn_coins_keyboard():
    buttons = []
    for key, ad in AD_LINKS.items():
        buttons.append([InlineKeyboardButton(f"{ad['name']} - +{ad['reward']} Coin", callback_data=f"ad_{key}")])
    buttons.append([InlineKeyboardButton("Buy Coins", callback_data="buy_coins")])
    buttons.append([InlineKeyboardButton("Back", callback_data="my_wallet")])
    return InlineKeyboardMarkup(buttons)

def buy_coins_keyboard():
    buttons = []
    for pkg in COIN_PACKAGES:
        name = pkg["name"]
        if pkg.get("popular"): name += " POPULAR"
        if pkg.get("best_value"): name += " BEST VALUE"
        total = pkg["coins"] + pkg.get("bonus", 0)
        buttons.append([InlineKeyboardButton(f"{name} - {total} Coins ({pkg['price_ugx']:,} UGX)", callback_data=f"buy_pkg_{pkg['id']}")])
    buttons.append([InlineKeyboardButton("Back", callback_data="my_wallet")])
    return InlineKeyboardMarkup(buttons)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    referred_by = None
    if context.args and context.args[0].startswith("ref_"):
        try: referred_by = int(context.args[0].split("_")[1])
        except: pass
    content_preview = None
    if context.args and context.args[0].startswith("content_"):
        try: content_preview = int(context.args[0].split("_")[1])
        except: pass
    db = Database()
    existing = db.get_user(user.id)
    if not existing:
        db.create_user(user.id, user.username, user.first_name, user.last_name, referred_by)
        if referred_by:
            db.add_coins(referred_by, 0.5, "referral_bonus", f"Referred user {user.id}")
            await context.bot.send_message(referred_by, "Someone joined using your link! +0.5 Coins!")
    db.close()
    intro = "💎 COINCRUSH 💎\n\nWhere Desire Meets Reward\n\n🔥 WHAT IS COINCRUSH?\n• Chat anonymously with creators\n• Unlock exclusive locked content\n• Creators earn real money daily\n• Rise from Starlet to Superstar\n\n💰 EARN AS A CREATOR\n• Share photos, videos, chat sessions\n• Fans pay to unlock — you earn\n• Climb star levels, get featured\n• Withdraw to MTN/Airtel instantly\n\n🔓 UNLOCK AS A FAN\n• Browse creator profiles and previews\n• Buy coins or earn free via ads\n• Unlock exclusive content instantly\n• Chat 1-on-1 with your favorites\n\n🎁 JOIN THOUSANDS ALREADY EARNING!"
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("START NOW — IT IS FREE", callback_data="show_tiers")]])
    await update.message.reply_text(intro, reply_markup=keyboard)
    if content_preview:
        await show_content_preview(update, context, content_preview)

async def show_tiers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = "🎉 WELCOME TO COINCRUSH!\n\nChoose your path:\n\n👤 BROWSER — Free\nJust look around, see previews\n\n💎 FAN — 2,000 UGX/week\nUnlock all content, chat with creators\n\n🌟 CREATOR — 1,000 UGX once\nCreate and earn, withdraw to mobile money"
    await query.edit_message_text(text, reply_markup=tier_selection_keyboard())

async def handle_tier_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data
    db = Database()
    if data == "tier_browser":
        db.update_user_tier(user_id, "browser")
        await query.edit_message_text("You are now a BROWSER! Browse creators and see previews. Upgrade anytime to unlock content!", reply_markup=main_menu_keyboard("browser"))
    elif data == "tier_premium":
        await query.edit_message_text("💎 UPGRADE TO FAN\n\nGet unlimited access to locked content!\n\n✅ Unlock all creator content\n✅ Chat with creators\n✅ Priority matching\n✅ No ads\n\nPayment Options:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Weekly — 2,000 UGX", callback_data="pay_premium_weekly")],
                [InlineKeyboardButton("Monthly — 5,000 UGX (BEST VALUE)", callback_data="pay_premium_monthly")],
                [InlineKeyboardButton("Back", callback_data="show_tiers")],
            ]))
    elif data == "tier_creator":
        await query.edit_message_text("🌟 BECOME A CREATOR\n\nStart earning from your content!\n\n✅ Upload photos, videos, chat sessions\n✅ Fans pay to unlock — you earn\n✅ Climb star levels, get featured\n✅ Withdraw to MTN/Airtel instantly\n\nActivation: 1,000 UGX ONE-TIME\n(Less than a bottle of soda!)\n\nPay now to start earning:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Pay 1,000 UGX — MTN/Airtel", callback_data="pay_creator_activation")],
                [InlineKeyboardButton("Earn Free (Watch 2 Ads)", callback_data="earn_creator_activation")],
                [InlineKeyboardButton("Back", callback_data="show_tiers")],
            ]))
    db.close()

async def browse_creators(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    db = Database()
    creators = db.get_creators(10)
    db.close()
    if not creators:
        await query.edit_message_text("No creators yet! Be the first to become a creator!",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Become Creator", callback_data="become_creator")],
                [InlineKeyboardButton("Back", callback_data="main_menu")],
            ]))
        return
    text = "🔥 TOP CREATORS 🔥\n\n"
    keyboard = []
    for creator in creators:
        star_name = STAR_LEVELS.get(creator["star_level"], "Newbie")
        text += f"👤 {creator['display_name'] or creator['first_name']}\n{star_name}\n👁️ {creator['total_views']} views | 💖 {creator['total_likes']} likes\n🔓 {creator['total_unlocks']} unlocks\n\n"
        keyboard.append([InlineKeyboardButton(f"{creator['display_name'] or creator['first_name']} — {star_name}", callback_data=f"view_creator_{creator['user_id']}")])
    keyboard.append([InlineKeyboardButton("Back", callback_data="main_menu")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

async def view_creator(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    creator_id = int(query.data.split("_")[-1])
    db = Database()
    creator = db.get_creator(creator_id)
    user = db.get_user(creator_id)
    content_list = db.get_creator_content(creator_id)
    if not creator:
        await query.edit_message_text("Creator not found.")
        db.close()
        return
    star_name = STAR_LEVELS.get(creator["star_level"], "Newbie")
    text = f"👤 {creator['display_name'] or user['first_name']}\n📝 {creator['bio'] or 'No bio yet'}\n\n{star_name}\n🏆 Rank: #{creator.get('weekly_rank', 'N/A')} this week\n\n📊 STATS:\n• 📤 {len(content_list)} Content Items\n• 👁️ {creator['total_views']} Total Views\n• 💖 {creator['total_likes']} Total Likes\n• 🔓 {creator['total_unlocks']} Total Unlocks\n"
    keyboard = []
    for item in content_list[:5]:
        type_emoji = {"pic": "📷", "pic_album": "📷📷", "vid": "🎥", "vid_long": "🎬", "chat": "💬"}
        emoji = type_emoji.get(item["content_type"], "📄")
        keyboard.append([InlineKeyboardButton(f"{emoji} {item['caption'][:30]}... — {item['price_coins']} Coins", callback_data=f"view_content_{item['id']}")])
    keyboard.append([InlineKeyboardButton("Chat with Creator", callback_data=f"chat_creator_{creator_id}")])
    keyboard.append([InlineKeyboardButton("Follow", callback_data=f"follow_{creator_id}")])
    keyboard.append([InlineKeyboardButton("Back", callback_data="browse_creators")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    db.close()

async def view_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    content_id = int(query.data.split("_")[-1])
    db = Database()
    content = db.get_content(content_id)
    if not content:
        await query.edit_message_text("Content not found.")
        db.close()
        return
    db.increment_content_views(content_id)
    creator = db.get_creator(content["creator_id"])
    creator_user = db.get_user(content["creator_id"])
    c = db.conn.cursor()
    c.execute("SELECT id FROM unlocks WHERE content_id = ? AND viewer_id = ?", (content_id, user_id))
    already_unlocked = c.fetchone() is not None
    type_emoji = {"pic": "📷", "pic_album": "📷📷", "vid": "🎥", "vid_long": "🎬", "chat": "💬"}
    emoji = type_emoji.get(content["content_type"], "📄")
    text = f"{emoji} {content['caption'] or 'Untitled'}\n\n👤 By: {creator['display_name'] or creator_user['first_name']}\n⭐ {STAR_LEVELS.get(creator['star_level'], 'Newbie')}\n👁️ {content['total_views'] + 1} views | 💖 {content['total_likes']} likes\n"
    if already_unlocked:
        text += "\n✅ ALREADY UNLOCKED"
        keyboard = [[InlineKeyboardButton("Back", callback_data=f"view_creator_{content['creator_id']}")]]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
        if content["content_type"] in ["pic", "pic_album"]:
            await context.bot.send_photo(user_id, content["file_id"])
        elif content["content_type"] in ["vid", "vid_long"]:
            await context.bot.send_video(user_id, content["file_id"])
    else:
        text += f"\n🔒 LOCKED CONTENT\n💰 Unlock for {content['price_coins']} Coins ({int(content['price_coins'] * 1000):,} UGX)"
        keyboard = [
            [InlineKeyboardButton(f"Unlock ({content['price_coins']} Coins)", callback_data=f"unlock_{content_id}")],
            [InlineKeyboardButton("Earn Free Coins", callback_data="earn_coins")],
            [InlineKeyboardButton("Back", callback_data=f"view_creator_{content['creator_id']}")],
        ]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    db.close()

async def unlock_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    content_id = int(query.data.split("_")[-1])
    db = Database()
    content = db.get_content(content_id)
    if not content:
        await query.edit_message_text("Content not found.")
        db.close()
        return
    price = content["price_coins"]
    balance = db.get_coins_balance(user_id)
    if balance < price:
        await query.edit_message_text(f"Not enough coins! Need: {price} Coins. You have: {balance} Coins. Get more coins:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Earn Free Coins", callback_data="earn_coins")],
                [InlineKeyboardButton("Buy Coins", callback_data="buy_coins")],
                [InlineKeyboardButton("Back", callback_data=f"view_content_{content_id}")],
            ]))
        db.close()
        return
    creator_earn = price * CREATOR_EARN_PERCENT
    platform_fee = price * PLATFORM_FEE_PERCENT
    db.deduct_coins(user_id, price, "content_unlock", f"Unlocked content {content_id}")
    db.add_coins(content["creator_id"], creator_earn, "creator_earn", f"Earn from content {content_id}")
    db.add_unlock(content_id, user_id, price, creator_earn, platform_fee)
    await context.bot.send_message(content["creator_id"], f"New Unlock! Someone unlocked your content! +{creator_earn} Coins added!")
    await query.edit_message_text("UNLOCKED! Enjoy your content!")
    if content["content_type"] in ["pic", "pic_album"]:
        await context.bot.send_photo(user_id, content["file_id"])
    elif content["content_type"] in ["vid", "vid_long"]:
        await context.bot.send_video(user_id, content["file_id"])
    db.close()

async def creator_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = Database()
    creator = db.get_creator(user_id)
    if not creator:
        await query.edit_message_text("You are not a creator yet!")
        db.close()
        return
    star_name = STAR_LEVELS.get(creator["star_level"], "Newbie")
    next_level = min(creator["star_level"] + 1, 10)
    progress = min(100, (creator["total_unlocks"] / (next_level * 10)) * 100) if next_level * 10 > 0 else 100
    text = f"CREATOR DASHBOARD\n👤 {creator['display_name']}\n\n{star_name}\nProgress to {STAR_LEVELS.get(next_level, 'Icon')}: {int(progress)}%\n\n📊 STATS:\n• 👁️ Total Views: {creator['total_views']}\n• 💖 Total Likes: {creator['total_likes']}\n• 🔓 Total Unlocks: {creator['total_unlocks']}\n• 📤 Content Items: {len(db.get_creator_content(user_id))}\n\n💰 EARNINGS:\n• Total Earned: {creator['total_earned']:,} Coins\n• Withdrawn: {creator['withdrawn_amount']:,} Coins\n• Available: {creator['total_earned'] - creator['withdrawn_amount']:,} Coins\n"
    keyboard = [
        [InlineKeyboardButton("Upload Content", callback_data="upload_content")],
        [InlineKeyboardButton("View My Content", callback_data="my_content")],
        [InlineKeyboardButton("Withdraw Earnings", callback_data="withdraw")],
        [InlineKeyboardButton("Promote Profile", callback_data="promote")],
        [InlineKeyboardButton("Main Menu", callback_data="main_menu")],
    ]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    db.close()

async def upload_content_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Upload Content. What type of content?", reply_markup=content_type_keyboard())

async def handle_content_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    content_type = query.data.replace("content_", "")
    context.user_data["upload_type"] = content_type
    price = CONTENT_PRICES.get(content_type, 1)
    await query.edit_message_text(f"Upload {content_type.upper()}. Price: {price} Coins ({int(price * 1000):,} UGX). Send your {content_type} now (photo/video):",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data="creator_dashboard")]]))
    context.user_data["awaiting_content"] = True

async def handle_content_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not context.user_data.get("awaiting_content"):
        return
    content_type = context.user_data.get("upload_type")
    if not content_type:
        return
    file_id = None
    if update.message.photo:
        file_id = update.message.photo[-1].file_id
    elif update.message.video:
        file_id = update.message.video.file_id
    if not file_id:
        await update.message.reply_text("Please send a photo or video.")
        return
    context.user_data["temp_file_id"] = file_id
    await update.message.reply_text("File received! Now send a caption/description:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data="creator_dashboard")]]))
    context.user_data["awaiting_caption"] = True
    context.user_data["awaiting_content"] = False

async def handle_content_caption(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not context.user_data.get("awaiting_caption"):
        return
    caption = update.message.text
    content_type = context.user_data.get("upload_type")
    file_id = context.user_data.get("temp_file_id")
    price = CONTENT_PRICES.get(content_type, 1)
    db = Database()
    content_id = db.add_content(user_id, content_type, file_id, caption, price)
    db.close()
    share_link = f"https://t.me/CoinCrushBot?start=content_{content_id}"
    await update.message.reply_text(f"Content Uploaded! {content_type.upper()}: {caption}. Price: {price} Coins. Share Link: {share_link}. Share this everywhere to get fans!",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Share to WhatsApp", url=f"https://wa.me/?text=Check%20out%20my%20exclusive%20content%20on%20CoinCrush!%20{share_link}")],
            [InlineKeyboardButton("Share to Twitter", url=f"https://twitter.com/intent/tweet?text=Unlock%20my%20exclusive%20content%20on%20CoinCrush!%20{share_link}")],
            [InlineKeyboardButton("Dashboard", callback_data="creator_dashboard")],
        ]))
    context.user_data["awaiting_caption"] = False

async def my_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = Database()
    user = db.get_user(user_id)
    balance = db.get_coins_balance(user_id)
    db.close()
    text = f"MY WALLET\n\n💎 Coin Balance: {balance} Coins\n💵 Value: {int(balance * 1000):,} UGX\n\n📊 TIER: {user['tier'].upper()}\n"
    if user["tier"] == "browser":
        text += "You can only browse previews. Upgrade to unlock content!"
    elif user["tier"] == "premium":
        expires = user["tier_expires"]
        if expires: text += f"Expires: {expires}"
    elif user["tier"] == "creator":
        text += "You can create and earn!"
    keyboard = [
        [InlineKeyboardButton("Earn Free Coins", callback_data="earn_coins")],
        [InlineKeyboardButton("Buy Coins", callback_data="buy_coins")],
        [InlineKeyboardButton("Back", callback_data="main_menu")],
    ]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

async def earn_coins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Earn Free Coins. Visit sponsor links to earn coins instantly! Stay on each site for 30 seconds. Bot verifies automatically.", reply_markup=earn_coins_keyboard())

async def handle_ad_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    ad_key = query.data.replace("ad_", "")
    if ad_key not in AD_LINKS:
        await query.edit_message_text("Invalid ad link.")
        return
    ad = AD_LINKS[ad_key]
    token = str(uuid.uuid4())[:12]
    db = Database()
    db.add_ad_click(user_id, ad_key, token)
    db.close()
    context.user_data["pending_ad_token"] = token
    context.user_data["ad_click_time"] = datetime.now()
    redirect_url = f"{ad['url']}&ref=coincrush&token={token}"
    await query.edit_message_text(f"{ad['name']}. Stay on the site for 30 seconds then click Verify to get +{ad['reward']} Coin!",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(f"Visit {ad['name']}", url=redirect_url)],
            [InlineKeyboardButton("Verify (30 sec)", callback_data=f"verify_ad_{token}")],
            [InlineKeyboardButton("Back", callback_data="earn_coins")],
        ]))

async def verify_ad(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    token = query.data.split("_")[-1]
    db = Database()
    ad_click = db.get_ad_click(token)
    if not ad_click or ad_click["user_id"] != user_id:
        await query.edit_message_text("Invalid verification.")
        db.close()
        return
    if ad_click["status"] == "verified":
        await query.edit_message_text("Already verified!")
        db.close()
        return
    clicked_at = datetime.fromisoformat(ad_click["clicked_at"])
    elapsed = (datetime.now() - clicked_at).total_seconds()
    if elapsed < 30:
        remaining = int(30 - elapsed)
        await query.edit_message_text(f"Please wait {remaining} more seconds...",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Verify Again", callback_data=f"verify_ad_{token}")]]))
        db.close()
        return
    db.verify_ad_click(token)
    reward = ad_click["reward_coins"]
    db.add_coins(user_id, reward, "ad_reward", f"Ad click {ad_click['ad_key']}")
    new_balance = db.get_coins_balance(user_id)
    db.close()
    await query.edit_message_text(f"VERIFIED! +{reward} Coin added! New Balance: {new_balance} Coins",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Earn More", callback_data="earn_coins")],
            [InlineKeyboardButton("Wallet", callback_data="my_wallet")],
        ]))

async def buy_coins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Buy Coins. Get coins instantly with Mobile Money! BONUS coins on bulk purchases!", reply_markup=buy_coins_keyboard())

async def handle_buy_package(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    pkg_id = int(query.data.split("_")[-1])
    pkg = next((p for p in COIN_PACKAGES if p["id"] == pkg_id), None)
    if not pkg:
        await query.edit_message_text("Package not found.")
        return
    total_coins = pkg["coins"] + pkg.get("bonus", 0)
    await query.edit_message_text(f"Buy {pkg['name']}. {pkg['coins']} Coins + {pkg.get('bonus', 0)} Bonus = {total_coins} Total. Price: {pkg['price_ugx']:,} UGX. Pay with MTN or Airtel Money:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("MTN Mobile Money", callback_data=f"pay_mtn_{pkg_id}")],
            [InlineKeyboardButton("Airtel Money", callback_data=f"pay_airtel_{pkg_id}")],
            [InlineKeyboardButton("Back", callback_data="buy_coins")],
        ]))

async def handle_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    parts = query.data.split("_")
    method = parts[1]
    pkg_id = int(parts[2])
    pkg = next((p for p in COIN_PACKAGES if p["id"] == pkg_id), None)
    await query.edit_message_text(f"Payment Instructions. Amount: {pkg['price_ugx']:,} UGX. Method: {method.upper()} Mobile Money. Steps: 1. Dial *165# (MTN) or *185# (Airtel) 2. Select Send Money 3. Enter: {ADMIN_MOBILE_MONEY} 4. Amount: {pkg['price_ugx']:,} UGX 5. Reference: COIN{user_id} 6. Confirm with PIN. After payment, click I have Paid:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("I have Paid", callback_data=f"confirm_pay_{pkg_id}")],
            [InlineKeyboardButton("Cancel", callback_data="buy_coins")],
        ]))

async def confirm_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    pkg_id = int(query.data.split("_")[-1])
    pkg = next((p for p in COIN_PACKAGES if p["id"] == pkg_id), None)
    total_coins = pkg["coins"] + pkg.get("bonus", 0)
    db = Database()
    db.add_coins(user_id, total_coins, "purchase", f"Bought {pkg['name']}")
    new_balance = db.get_coins_balance(user_id)
    db.close()
    await context.bot.send_message(ADMIN_MOBILE_MONEY, f"NEW PAYMENT. User: {user_id}. Package: {pkg['name']}. Amount: {pkg['price_ugx']:,} UGX. Please verify and confirm!")
    await query.edit_message_text(f"PAYMENT RECEIVED! +{total_coins} Coins added! New Balance: {new_balance} Coins. Happy unlocking!",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Browse Creators", callback_data="browse_creators")],
            [InlineKeyboardButton("Wallet", callback_data="my_wallet")],
        ]))

async def withdraw_earnings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = Database()
    creator = db.get_creator(user_id)
    if not creator:
        await query.edit_message_text("You are not a creator.")
        db.close()
        return
    available = creator["total_earned"] - creator["withdrawn_amount"]
    if available < 10:
        await query.edit_message_text(f"Minimum withdrawal: 10 Coins (10,000 UGX). You have: {available} Coins",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Upload More Content", callback_data="upload_content")],
                [InlineKeyboardButton("Dashboard", callback_data="creator_dashboard")],
            ]))
        db.close()
        return
    ugx_amount = int(available * 1000 * CREATOR_EARN_PERCENT)
    platform_cut = int(available * 1000 * PLATFORM_FEE_PERCENT)
    await query.edit_message_text(f"WITHDRAW EARNINGS. Available: {available} Coins. You will receive: {ugx_amount:,} UGX (75%). Platform fee: {platform_cut:,} UGX (25%). Withdraw to: {creator.get('mobile_money_number', 'Not set')}. Confirm withdrawal?",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(f"Withdraw {ugx_amount:,} UGX", callback_data="confirm_withdraw")],
            [InlineKeyboardButton("Dashboard", callback_data="creator_dashboard")],
        ]))
    db.close()

async def confirm_withdrawal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = Database()
    creator = db.get_creator(user_id)
    available = creator["total_earned"] - creator["withdrawn_amount"]
    ugx_amount = int(available * 1000 * CREATOR_EARN_PERCENT)
    c = db.conn.cursor()
    c.execute("INSERT INTO withdrawals (user_id, amount_ugx, mobile_money_number, status) VALUES (?, ?, ?, ?)",
              (user_id, ugx_amount, creator.get("mobile_money_number", ""), "pending"))
    c.execute("UPDATE creators SET withdrawn_amount = withdrawn_amount + ? WHERE user_id = ?", (available, user_id))
    db.conn.commit()
    db.close()
    await context.bot.send_message(ADMIN_MOBILE_MONEY, f"NEW WITHDRAWAL REQUEST. User: {user_id}. Amount: {ugx_amount:,} UGX. To: {creator.get('mobile_money_number', 'N/A')}. Approve with /approve_{c.lastrowid}")
    await query.edit_message_text(f"WITHDRAWAL REQUESTED! {ugx_amount:,} UGX to {creator.get('mobile_money_number', 'N/A')}. Processing time: 1-24 hours. You will receive SMS confirmation. Keep creating to earn more!",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Upload More", callback_data="upload_content")],
            [InlineKeyboardButton("Dashboard", callback_data="creator_dashboard")],
        ]))

async def find_match(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = Database()
    partner = db.get_active_chat(user_id)
    if partner:
        await query.edit_message_text("You are already in a chat! Use /quit to end it first.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("End Chat", callback_data="quit_chat")]]))
        db.close()
        return
    user = db.get_user(user_id)
    if user["tier"] == "browser":
        await query.edit_message_text("Browsers cannot chat! Upgrade to Fan or Creator to start chatting.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Upgrade", callback_data="upgrade_fan")],
                [InlineKeyboardButton("Back", callback_data="main_menu")],
            ]))
        db.close()
        return
    match_id = db.get_queue_match(user_id)
    if match_id:
        db.remove_from_queue(match_id)
        db.remove_from_queue(user_id)
        db.create_chat(user_id, match_id)
        await context.bot.send_message(match_id, "MATCH FOUND! Say hi to your new match! Chat expires in 30 minutes. Use /quit to end chat.")
        await query.edit_message_text("MATCH FOUND! Say hi to your new match! Chat expires in 30 minutes. Use /quit to end chat.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("End Chat", callback_data="quit_chat")]]))
    else:
        db.add_to_queue(user_id)
        await query.edit_message_text("SEARCHING... Looking for your perfect match! We will notify you when found. This may take a few minutes.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data="cancel_search")]]))
    db.close()

async def handle_chat_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    db = Database()
    partner_id = db.get_active_chat(user_id)
    db.close()
    if not partner_id:
        await update.message.reply_text("You are not in a chat. Use /search or click Find Match to start!")
        return
    if update.message.text:
        await context.bot.send_message(partner_id, f"💬 {update.message.text}")
    elif update.message.photo:
        await context.bot.send_photo(partner_id, update.message.photo[-1].file_id)
    elif update.message.video:
        await context.bot.send_video(partner_id, update.message.video.file_id)

async def quit_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    db = Database()
    partner_id = db.end_chat(user_id)
    db.remove_from_queue(user_id)
    db.close()
    if partner_id:
        await context.bot.send_message(partner_id, "Your partner left the chat. Use /search to find someone new!")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text("Chat ended. Use /search to find a new match!")
    else:
        await update.message.reply_text("Chat ended. Use /search to find a new match!")

async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = Database()
    user = db.get_user(user_id)
    db.close()
    await query.edit_message_text("COINCRUSH MAIN MENU. What would you like to do?", reply_markup=main_menu_keyboard(user["tier"]))

async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("SETTINGS. Coming soon! Change profile, Set mobile money number, Notification preferences",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Back", callback_data="main_menu")]]))

async def cancel_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = Database()
    db.remove_from_queue(user_id)
    db.close()
    await query.edit_message_text("Search cancelled.", reply_markup=main_menu_keyboard())

async def promote_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    share_link = f"https://t.me/CoinCrushBot?start=ref_{user_id}"
    await query.edit_message_text(f"PROMOTE YOUR PROFILE. Your share link: {share_link}. Share everywhere to get more fans! REFERRAL REWARDS: Friend joins = +0.5 Coin, Friend unlocks content = +1 Coin, Friend becomes creator = +5 Coins",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Share to WhatsApp", url=f"https://wa.me/?text=Check%20out%20my%20profile%20on%20CoinCrush!%20{share_link}")],
            [InlineKeyboardButton("Share to Twitter", url=f"https://twitter.com/intent/tweet?text=Check%20out%20my%20profile%20on%20CoinCrush!%20{share_link}")],
            [InlineKeyboardButton("Dashboard", callback_data="creator_dashboard")],
        ]))

async def my_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = Database()
    content_list = db.get_creator_content(user_id)
    db.close()
    if not content_list:
        await query.edit_message_text("No content yet! Upload your first content now.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Upload Content", callback_data="upload_content")],
                [InlineKeyboardButton("Dashboard", callback_data="creator_dashboard")],
            ]))
        return
    text = "MY CONTENT\n\n"
    keyboard = []
    for item in content_list:
        type_emoji = {"pic": "📷", "pic_album": "📷📷", "vid": "🎥", "vid_long": "🎬", "chat": "💬"}
        emoji = type_emoji.get(item["content_type"], "📄")
        text += f"{emoji} {item['caption'][:30]}... — {item['price_coins']} Coins\n👁️ {item['total_views']} views | 🔓 {item['total_unlocks']} unlocks\n\n"
    keyboard.append([InlineKeyboardButton("Upload More", callback_data="upload_content")])
    keyboard.append([InlineKeyboardButton("Dashboard", callback_data="creator_dashboard")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    db = Database()
    stats = db.get_stats()
    db.close()
    text = (f"PLATFORM STATS\n\n"
            f"👥 Total Users: {stats['total_users']}\n"
            f"🌟 Active Creators: {stats['active_creators']}\n"
            f"📤 Total Content: {stats['total_content']}\n"
            f"🔓 Total Unlocks: {stats['total_unlocks']}\n"
            f"💰 Platform Revenue: {stats['platform_revenue']:,} Coins\n"
            f"💵 Pending Withdrawals: {stats['pending_withdrawals']}\n")
    await update.message.reply_text(text)

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Update {update} caused error {context.error}")
    if update and update.effective_message:
        await update.effective_message.reply_text("Something went wrong. Please try again.")

def main():
    init_db()
    logger.info("Database initialized!")
    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("quit", quit_chat))
    application.add_handler(CommandHandler("search", find_match))
    application.add_handler(CommandHandler("admin", admin_stats))
    application.add_handler(CallbackQueryHandler(show_tiers, pattern="^show_tiers$"))
    application.add_handler(CallbackQueryHandler(handle_tier_selection, pattern="^tier_"))
    application.add_handler(CallbackQueryHandler(browse_creators, pattern="^browse_creators$"))
    application.add_handler(CallbackQueryHandler(view_creator, pattern="^view_creator_"))
    application.add_handler(CallbackQueryHandler(view_content, pattern="^view_content_"))
    application.add_handler(CallbackQueryHandler(unlock_content, pattern="^unlock_"))
    application.add_handler(CallbackQueryHandler(creator_dashboard, pattern="^creator_dashboard$"))
    application.add_handler(CallbackQueryHandler(upload_content_start, pattern="^upload_content$"))
    application.add_handler(CallbackQueryHandler(handle_content_type, pattern="^content_"))
    application.add_handler(CallbackQueryHandler(my_wallet, pattern="^my_wallet$"))
    application.add_handler(CallbackQueryHandler(earn_coins, pattern="^earn_coins$"))
    application.add_handler(CallbackQueryHandler(handle_ad_click, pattern="^ad_"))
    application.add_handler(CallbackQueryHandler(verify_ad, pattern="^verify_ad_"))
    application.add_handler(CallbackQueryHandler(buy_coins, pattern="^buy_coins$"))
    application.add_handler(CallbackQueryHandler(handle_buy_package, pattern="^buy_pkg_"))
    application.add_handler(CallbackQueryHandler(handle_payment, pattern="^pay_"))
    application.add_handler(CallbackQueryHandler(confirm_payment, pattern="^confirm_pay_"))
    application.add_handler(CallbackQueryHandler(withdraw_earnings, pattern="^withdraw$"))
    application.add_handler(CallbackQueryHandler(confirm_withdrawal, pattern="^confirm_withdraw$"))
    application.add_handler(CallbackQueryHandler(find_match, pattern="^find_match$"))
    application.add_handler(CallbackQueryHandler(quit_chat, pattern="^quit_chat$"))
    application.add_handler(CallbackQueryHandler(main_menu, pattern="^main_menu$"))
    application.add_handler(CallbackQueryHandler(settings, pattern="^settings$"))
    application.add_handler(CallbackQueryHandler(cancel_search, pattern="^cancel_search$"))
    application.add_handler(CallbackQueryHandler(promote_profile, pattern="^promote$"))
    application.add_handler(CallbackQueryHandler(my_content, pattern="^my_content$"))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_chat_message))
    application.add_handler(MessageHandler(filters.PHOTO, handle_content_upload))
    application.add_handler(MessageHandler(filters.VIDEO, handle_content_upload))
    application.add_error_handler(error_handler)
    logger.info("CoinCrush Bot is running!")
    application.run_polling()

if __name__ == "__main__":
    main()
