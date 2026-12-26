import os
import sqlite3
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== CONFIG ====================
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_FROM_BOTFATHER")
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "-1005943388815"))
OWNER_CHAT_ID = int(os.getenv("OWNER_CHAT_ID", "8644217198"))

DELIVERY_FEE = 100
PICKUP_FEE = 0

PAYMENT_METHODS = {
    "telebirr": "Telebirr — 09XXXXXXXX (Name)",
    "cbe": "CBE — 1000XXXXXXXXX (Name)",
    "abyssinia": "Bank of Abyssinia — XXXXXXXX (Name)",
    "awash": "Awash Bank — XXXXXXXX (Name)",
    "dashen": "Dashen Bank — XXXXXXXX (Name)",
    "other": "Other Bank / Cash on Confirmation",
}

MENU = {
    "Breakfast": {
        "Theos breakfast combo": 600,
        "Theos habeshan breakfast combo": 800,
        "Normal chechebsa": 300,
        "Special chechebsa": 450,
        "Kuanta firfir": 250,
        "Firfir": 250,
        "Enkulal firfir": 250,
        "Avocado toast": 300,
        "Avocado toast (boiled/fried egg)": 250,
        "French toast": 350,
        "Pancake": 450,
    },
    "Habeshan": {
        "Theos special combo": 1800,
        "Chekna tibs": 550,
        "Kuanta firfir": 450,
        "Tefersho": 250,
    },
    "Burgers & Fries": {
        "Cheese burger": 450,
        "Double burger": 520,
        "Smash burger": 500,
        "Chicken burger": 700,
        "Normal fries": 150,
        "Theos special fries": 400,
    },
    "Pizza": {
        "Theos special pizza (Small)": 500,
        "Theos special pizza (Large)": 650,
        "Tuna pizza (Small)": 450,
        "Tuna pizza (Large)": 650,
        "Chicken pizza (Small)": 500,
        "Chicken pizza (Large)": 700,
        "Meat lover pizza": 450,
        "Vegetable pizza": 350,
    },
    "Fetira & Chechebsa": {
        "Normal fetira": 200,
        "Special fetira": 280,
        "Normal chechebsa": 250,
        "Special chechebsa": 350,
    },
    "Burrito & Shawarma": {
        "Tuna shawarma": 600,
        "Beef shawarma": 450,
        "Chicken shawarma": 500,
        "Vegetable shawarma": 300,
        "Theos special shawarma": 550,
        "Tuna burrito": 450,
        "Beef burrito": 470,
        "Chicken burrito": 520,
        "Vegetable burrito": 320,
        "Theos special burrito": 600,
    },
    "Chaofan": {
        "Beef chaofan": 450,
        "Chicken chaofan": 500,
        "Vegetable chaofan": 300,
        "Mixed chaofan": 550,
    },
    "Hot Drinks": {
        "Hot chocolate": 120,
        "Macchiato": 75,
        "Milk": 80,
        "Ginger tea": 60,
        "Tea": 50,
        "Peanut tea": 70,
        "Orange tea": 80,
        "Pineapple tea": 80,
        "Mango tea": 80,
        "Fasting special tea": 90,
        "Theos special fruit tea": 100,
        "Coffee": 70,
    },
    "Iced Drinks": {
        "Iced Spanish latte": 300,
        "Affogato": 300,
        "Iced latte / classic iced latte": 200,
        "Cookie butter iced latte": 300,
        "Caramel iced latte": 220,
        "Chocolate iced latte": 220,
        "Oreo caramel latte": 220,
    },
    "Milkshakes": {
        "Strawberry milkshake": 300,
        "Oreo milkshake": 300,
        "Caramel milkshake": 300,
        "Chocolate milkshake": 300,
        "Vanilla milkshake": 300,
    },
    "Mojito & Smoothies": {
        "Theos blue mojito": 225,
        "Strawberry mojito": 225,
        "Pineapple mojito": 225,
        "Mango mojito": 225,
        "Strawberry banana smoothie": 300,
        "Mango pineapple smoothie": 300,
        "Peanut butter banana smoothie": 300,
        "Chocolate indulgence": 300,
        "Watermelon smoothie": 300,
    },
}

# ==================== DATABASE ====================
DB_PATH = os.getenv("DB_PATH", "orders.db")


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT,
            full_name TEXT,
            items_summary TEXT NOT NULL,
            subtotal INTEGER NOT NULL,
            service_type TEXT NOT NULL,
            service_fee INTEGER NOT NULL,
            total INTEGER NOT NULL,
            payment_method TEXT NOT NULL,
            phone TEXT,
            address TEXT,
            status TEXT DEFAULT 'NEW',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


def save_order(data: dict) -> int:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO orders (
            user_id, username, full_name, items_summary, subtotal,
            service_type, service_fee, total, payment_method, phone, address
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["user_id"],
            data.get("username"),
            data.get("full_name"),
            data["items_summary"],
            data["subtotal"],
            data["service_type"],
            data["service_fee"],
            data["total"],
            data["payment_method"],
            data.get("phone"),
            data.get("address"),
        ),
    )
    order_id = cur.lastrowid
    conn.commit()
    conn.close()
    return order_id


# ==================== KEYBOARDS ====================
def main_menu_kb():
    rows = []
    cats = list(MENU.keys())
    for i in range(0, len(cats), 2):
        row = [InlineKeyboardButton(cats[i], callback_data=f"cat|{i}")]
        if i + 1 < len(cats):
            row.append(InlineKeyboardButton(cats[i + 1], callback_data=f"cat|{i+1}"))
        rows.append(row)
    rows.append([InlineKeyboardButton("🛒 Cart / Checkout", callback_data="cart")])
    return InlineKeyboardMarkup(rows)


def category_kb(cat_idx: int):
    cat_name = list(MENU.keys())[cat_idx]
    items = MENU[cat_name]
    rows = []
    for item_idx, (name, price) in enumerate(items.items()):
        rows.append(
            [
                InlineKeyboardButton(
                    f"{name} — {price} ETB",
                    callback_data=f"add|{cat_idx}|{item_idx}",
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton("⬅️ Categories", callback_data="home"),
            InlineKeyboardButton("🛒 Cart", callback_data="cart"),
        ]
    )
    return InlineKeyboardMarkup(rows)


def cart_kb(has_items: bool):
    rows = []
    if has_items:
        rows.append([InlineKeyboardButton("✅ Checkout", callback_data="checkout")])
        rows.append([InlineKeyboardButton("🗑 Clear Cart", callback_data="clear_cart")])
    rows.append([InlineKeyboardButton("⬅️ Back to Menu", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def service_kb():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(f"🛵 Delivery (+{DELIVERY_FEE} ETB)", callback_data="svc|Delivery")],
            [InlineKeyboardButton("🏃 Pickup (0 ETB)", callback_data="svc|Pickup")],
            [InlineKeyboardButton("⬅️ Back to Cart", callback_data="cart")],
        ]
    )


def payment_kb():
    rows = [
        [InlineKeyboardButton(label.split(" — ")[0], callback_data=f"pay|{key}")]
        for key, label in PAYMENT_METHODS.items()
    ]
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data="checkout")])
    return InlineKeyboardMarkup(rows)


# ==================== HELPERS ====================
def get_cart(context: ContextTypes.DEFAULT_TYPE) -> dict:
    return context.user_data.setdefault("cart", {})


def cart_summary(cart: dict):
    lines = []
    subtotal = 0
    for key, qty in cart.items():
        cat_idx, item_idx = map(int, key.split(":"))
        cat_name = list(MENU.keys())[cat_idx]
        item_name, price = list(MENU[cat_name].items())[item_idx]
        line_total = price * qty
        subtotal += line_total
        lines.append(f"• {item_name} x{qty} = {line_total} ETB")
    return "\n".join(lines), subtotal


# ==================== HANDLERS ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("awaiting", None)
    await update.message.reply_text(
        "🍽 *Welcome to Theos Food Court!*\n"
        "Select a category below to start your order:",
        parse_mode="Markdown",
        reply_markup=main_menu_kb(),
    )


async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    cart = get_cart(context)

    if data == "home":
        context.user_data.pop("awaiting", None)
        await query.edit_message_text(
            "🍽 *Theos Food Court Menu*\nChoose a category:",
            parse_mode="Markdown",
            reply_markup=main_menu_kb(),
        )

    elif data.startswith("cat|"):
        cat_idx = int(data.split("|")[1])
        cat_name = list(MENU.keys())[cat_idx]
        await query.edit_message_text(
            f"📋 *{cat_name}*\nTap an item to add to cart:",
            parse_mode="Markdown",
            reply_markup=category_kb(cat_idx),
        )

    elif data.startswith("add|"):
        _, cat_idx_s, item_idx_s = data.split("|")
        key = f"{cat_idx_s}:{item_idx_s}"
        cart[key] = cart.get(key, 0) + 1
        cat_name = list(MENU.keys())[int(cat_idx_s)]
        item_name, _ = list(MENU[cat_name].items())[int(item_idx_s)]
        await query.answer(f"Added {item_name} (x{cart[key]})", show_alert=False)

    elif data == "cart":
        context.user_data.pop("awaiting", None)
        if not cart:
            await query.edit_message_text(
                "🛒 Your cart is empty.", reply_markup=cart_kb(False)
            )
            return
        text, subtotal = cart_summary(cart)
        await query.edit_message_text(
            f"🛒 *Your Cart*\n{text}\n\n*Subtotal:* {subtotal} ETB",
            parse_mode="Markdown",
            reply_markup=cart_kb(True),
)
