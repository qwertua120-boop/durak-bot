import json
import os
import asyncio
import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# --- SOZLAMALAR ---
TOKEN = "8787260299:AAFe4qRcY1yvab6RcnDMObbSQZ8ygh4pDOs"
ADMIN_ID = 8702674463
WEB_APP_URL = "".join(["https://", "durak-bot-77fe", ".onrender.com"])
DB_FILE = "users.json"
# --- O'YIN SAHIFASI (HTML + JS) ---
GAME_HTML = """<!DOCTYPE html>
<html lang="uz">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Durak Battle</title>
    <script src="https://telegram.org"></script>
    <style>
        body { background: #1b4d3e; color: white; font-family: sans-serif; text-align: center; margin: 0; padding: 15px; }
        .header { display: flex; justify-content: space-between; align-items: center; background: rgba(0,0,0,0.35); padding: 12px 15px; border-radius: 12px; margin-bottom: 15px; }
        .card-table { background: #23634f; border: 3px solid #d4af37; border-radius: 18px; padding: 20px; min-height: 200px; margin-bottom: 15px; }
        .cards { display: flex; justify-content: center; gap: 8px; flex-wrap: wrap; margin-top: 15px; }
        .card { background: white; color: black; width: 52px; height: 76px; border-radius: 8px; display: flex; align-items: center; justify-content: center; font-size: 19px; font-weight: bold; cursor: pointer; box-shadow: 0 4px 6px rgba(0,0,0,0.3); user-select: none; }
        .card.red { color: #d32f2f; }
        button { background: #d4af37; color: black; border: none; padding: 12px 22px; font-size: 16px; font-weight: bold; border-radius: 10px; cursor: pointer; margin: 5px; }
        .admin-badge { background: #e53935; color: white; padding: 3px 7px; border-radius: 6px; font-size: 11px; margin-left: 5px; }
    </style>
</head>
<body>
    <div class="header">
        <div>👤 <span id="username">O'yinchi</span><span id="adminTag" class="admin-badge" style="display:none;">ADMIN</span></div>
        <div>💰 <span id="coins">...</span> tanga</div>
    </div>
    <div class="card-table">
        <div id="status">Stavkani tanlang va o'yinni boshlang!</div>
        <div id="trump" style="margin-top:8px; font-size: 15px; color: #ffd54f;"></div>
        <div class="cards" id="tableCards"></div>
    </div>
    <div>
        <button onclick="startGame(20)">🃏 O'ynash (20 tanga)</button>
        <button onclick="startGame(50)">🔥 Katta o'yin (50 tanga)</button>
    </div>
    <div class="cards" id="playerHand"></div>
    <script>
        const tg = window.Telegram.WebApp;
        tg.expand();
        const user = tg.initDataUnsafe?.user || { id: 8702674463, first_name: "Admin" };
        document.getElementById("username").innerText = user.first_name;
        if (user.id === 8702674463) document.getElementById("adminTag").style.display = "inline-block";

        async function loadBalance() {
            const res = await fetch(`/api/user/${user.id}`);
            const data = await res.json();
            document.getElementById("coins").innerText = data.coins;
        }

        const suits = ['♠️', '♣️', '♥️', '♦️'];
        const ranks = [
            {name: '6', val: 6}, {name: '7', val: 7}, {name: '8', val: 8},
            {name: '9', val: 9}, {name: '10', val: 10}, {name: 'J', val: 11},
            {name: 'Q', val: 12}, {name: 'K', val: 13}, {name: 'A', val: 14}
        ];
        let hand = [], botHand = [], trumpSuit = '', currentBet = 0, wins = 0;

        async function startGame(bet) {
            const res = await fetch(`/api/bet`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({user_id: user.id, amount: -bet})
            });
            const data = await res.json();
            if (!data.ok) {
                document.getElementById("status").innerText = "❌ Tangangiz yetarli emas!";
                return;
            }
            document.getElementById("coins").innerText = data.coins;
            currentBet = bet;
            wins = 0;

            let deck = [];
            for (let s of suits) for (let r of ranks) deck.push({suit: s, name: r.name, val: r.val});
            deck.sort(() => Math.random() - 0.5);
            trumpSuit = deck[deck.length - 1].suit;
            document.getElementById("trump").innerText = `Kozir: ${trumpSuit}`;

            hand = deck.slice(0, 6);
            botHand = deck.slice(6, 12);
            document.getElementById("status").innerText = "Yurish uchun kartangizni bosing!";
            document.getElementById("tableCards").innerHTML = "";
            renderHand();
        }

        function renderHand() {
            const container = document.getElementById("playerHand");
            container.innerHTML = "";
            hand.forEach((c, idx) => {
                const div = document.createElement("div");
                div.className = "card " + ((c.suit === '♥️' || c.suit === '♦️') ? "red" : "");
                div.innerText = c.name + c.suit;
                div.onclick = () => playCard(idx);
                container.appendChild(div);
            });
        }

        async function playCard(idx) {
            const playerCard = hand.splice(idx, 1)[0];
            const botCard = botHand.pop();
            document.getElementById("tableCards").innerHTML = `
                <div class="card ${(playerCard.suit === '♥️' || playerCard.suit === '♦️') ? 'red' : ''}">${playerCard.name}${playerCard.suit}</div>
                <div class="card ${(botCard.suit === '♥️' || botCard.suit === '♦️') ? 'red' : ''}">${botCard.name}${botCard.suit}</div>
            `;
            let pScore = playerCard.val + (playerCard.suit === trumpSuit ? 20 : 0);
            let bScore = botCard.val + (botCard.suit === trumpSuit ? 20 : 0);

            if (pScore >= bScore) {
                wins++;
                document.getElementById("status").innerText = `🎉 Siz yutdingiz! (Hisob: ${wins} - ${6 - hand.length - wins})`;
            } else {
                document.getElementById("status").innerText = `🤖 Raqib urdi! (Hisob: ${wins} - ${6 - hand.length - wins})`;
            }
            renderHand();

            if (hand.length === 0) {
                if (wins >= 3) {
                    const winAmount = currentBet * 2;
                    const res = await fetch(`/api/bet`, {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({user_id: user.id, amount: winAmount})
                    });
                    const data = await res.json();
                    document.getElementById("coins").innerText = data.coins;
                    document.getElementById("status").innerText = `🏆 G'ALABA! Sizga +${winAmount} tanga berildi!`;
                } else {
                    document.getElementById("status").innerText = `😔 Yutqazdingiz! Yana urinib ko'ring.`;
                }
            }
        }
        loadBalance();
    </script>
</body>
</html>"""

# --- BAZA BILAN ISHLASH ---
def load_users():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(DB_FILE, "w") as f:
        json.dump(users, f, indent=4)

def get_or_create_user(uid: str, name="O'yinchi", username="Yo'q"):
    users = load_users()
    if uid not in users:
        users[uid] = {"name": name, "username": username, "coins": 100}
        save_users(users)
    return users[uid]

# --- VEB-SERVER ---
web_app = FastAPI()

@web_app.get("/", response_class=HTMLResponse)
async def serve_game():
    return GAME_HTML

@web_app.get("/api/user/{user_id}")
async def api_get_user(user_id: str):
    return get_or_create_user(user_id)

class BetRequest(BaseModel):
    user_id: int
    amount: int

@web_app.post("/api/bet")
async def api_bet(req: BetRequest):
    users = load_users()
    uid = str(req.user_id)
    user = get_or_create_user(uid)
    if user["coins"] + req.amount < 0:
        return {"ok": False, "coins": user["coins"]}
    users[uid]["coins"] += req.amount
    save_users(users)
    return {"ok": True, "coins": users[uid]["coins"]}

# --- BOT BUYRUQLARI ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = get_or_create_user(str(user.id), user.full_name, user.username or "Yo'q")
    
    keyboard = [
        [InlineKeyboardButton("🃏 Durak o'ynash", web_app=WebAppInfo(url=WEB_APP_URL))],
        [InlineKeyboardButton("💰 Balansim", callback_data="my_balance")]
    ]
    if user.id == ADMIN_ID:
        keyboard.append([InlineKeyboardButton("⚙️ Admin Panel", callback_data="admin_main")])

    await update.message.reply_text(
        f"👋 Salom, {user.first_name}!\n"
        f"💰 Balansingiz: **{user_data['coins']} tanga**\n\n"
        f"O'yinni boshlash uchun tugmani bosing:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    keyboard = [
        [InlineKeyboardButton("📊 Statistika", callback_data="admin_stats")],
        [InlineKeyboardButton("📢 Xabar tarqatish", callback_data="admin_broadcast")],
        [InlineKeyboardButton("➕ Tanga qo'shish/ayirish", callback_data="admin_add_coins")],
    ]
    text = "🛠 **Shaxsiy Admin Panel**\nKerakli bo'limni tanlang:"
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else:
