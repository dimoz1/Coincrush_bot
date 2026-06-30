# 💎 CoinCrush Bot

**Where Desire Meets Reward**

A Telegram-based creator monetization platform built for the Ugandan market. Users can browse creators, unlock exclusive content, and creators can earn money by sharing photos, videos, and chat sessions.

---

## 🚀 Quick Deploy to Render (One-Click)

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=YOUR_GITHUB_USERNAME/coincrush-bot)

Or follow the manual steps below.

---

## 📋 Features

| Feature | Description |
|---------|-------------|
| **3-Tier System** | Browser (Free), Fan (2,000 UGX/week), Creator (1,000 UGX once) |
| **Content Marketplace** | Creators upload locked content; fans pay to unlock |
| **Coin Economy** | Virtual coins for transactions (1 Coin = 1,000 UGX) |
| **Free Coin Earning** | Watch ads to earn free coins |
| **Star Ranking** | 10-level creator ranking system |
| **PesaPal Payments** | Mobile Money integration for Uganda |
| **Instant Withdrawals** | Creators withdraw earnings to MTN/Airtel |
| **Anonymous Chat** | 1-on-1 matching between users |

---

## 🛠️ Tech Stack

- **Python 3.11**
- **python-telegram-bot** (v20.7)
- **SQLite** (zero-config database)
- **APScheduler** (background tasks)
- **PesaPal API** (payments)
- **Adstera** (ad network)

---

## 📁 Repository Structure

```
coincrush-bot/
├── coincrush_bot.py      # Main bot file (complete application)
├── requirements.txt      # Python dependencies
├── Procfile             # Render process definition
├── render.yaml          # Render Blueprint config
├── .gitignore           # Git ignore rules
└── README.md            # This file
```

---

## 🔧 Manual Setup

### 1. Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/coincrush-bot.git
cd coincrush-bot
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Credentials

Edit `coincrush_bot.py` and update these lines with your own credentials:

```python
BOT_TOKEN = "your_bot_token_here"
PESAPAL_CONSUMER_KEY = "your_pesapal_key"
PESAPAL_CONSUMER_SECRET = "your_pesapal_secret"
ADMIN_MOBILE_MONEY = "your_mtn_number"
```

### 4. Run Locally

```bash
python coincrush_bot.py
```

---

## 🚀 Deploy to Render (Step-by-Step)

### Method 1: GitHub Integration (Recommended)

1. **Push to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/coincrush-bot.git
   git push -u origin main
   ```

2. **Connect to Render**
   - Go to [render.com](https://render.com) → Sign up
   - Click **"New +"** → **"Web Service"**
   - Select **"Build and deploy from a Git repository"**
   - Connect your GitHub account
   - Select `coincrush-bot` repository
   - Click **"Connect"**

3. **Configure Service**
   | Setting | Value |
   |---------|-------|
   | Name | `coincrush-bot` |
   | Region | `Ohio (US East)` or closest |
   | Branch | `main` |
   | Runtime | `Python 3` |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `python coincrush_bot.py` |
   | Plan | `Free` |

4. **Deploy**
   - Click **"Create Web Service"**
   - Render will auto-build and deploy
   - Wait for "Your service is live" message

### Method 2: Direct Upload (No GitHub)

1. Go to [render.com](https://render.com)
2. Click **"New +"** → **"Web Service"**
3. Select **"Upload files"** instead of GitHub
4. Upload `coincrush_bot.py` and `requirements.txt`
5. Set Start Command: `python coincrush_bot.py`
6. Deploy

---

## 💰 Pricing Structure

| Tier | Cost | Features |
|------|------|----------|
| **Browser** | Free | Browse previews only |
| **Fan** | 2,000 UGX/week | Unlock content, chat, no ads |
| **Creator** | 1,000 UGX (one-time) | Upload, earn, withdraw |

### Content Prices

| Type | Unlock Price |
|------|-------------|
| Photo | 500 UGX (0.5 Coins) |
| Photo Album | 2,000 UGX (2 Coins) |
| Short Video | 1,500 UGX (1.5 Coins) |
| Long Video | 5,000 UGX (5 Coins) |
| Chat Session | 2,000 UGX/30min (2 Coins) |

### Creator Earnings
- **Creator keeps**: 75% of every unlock
- **Platform fee**: 25% of every unlock
- **Minimum withdrawal**: 10 Coins (10,000 UGX)

---

## 🌟 Star Levels

| Level | Name | Requirement |
|-------|------|-------------|
| 1 | ⭐ Newbie | Starting level |
| 2 | ⭐⭐ Rising Star | First unlock |
| 3 | ⭐⭐⭐ Shining Star | 10+ unlocks |
| 4 | ⭐⭐⭐⭐ Bright Star | 25+ unlocks |
| 5 | ⭐⭐⭐⭐⭐ Super Star | 50+ unlocks |
| 6 | ⭐⭐⭐⭐⭐⭐ Mega Star | 100+ unlocks |
| 7 | ⭐⭐⭐⭐⭐⭐⭐ Ultra Star | 200+ unlocks |
| 8 | ⭐⭐⭐⭐⭐⭐⭐⭐ Hyper Star | 500+ unlocks |
| 9 | ⭐⭐⭐⭐⭐⭐⭐⭐⭐ Legend | 1,000+ unlocks |
| 10 | ⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐ Icon | 2,000+ unlocks |

---

## 📝 Admin Commands

| Command | Description |
|---------|-------------|
| `/admin` | View platform stats |
| `/approve_<id>` | Approve withdrawal (manual) |

---

## 🔒 Security Notes

- All content is stored via Telegram's file system (not locally)
- SQLite database is local and lightweight
- User passwords are NOT stored (Telegram handles auth)
- Content moderation is manual (admin review)

---

## 📞 Support

For issues or questions:
- Telegram: [@CoinCrushBot](https://t.me/CoinCrushBot)
- Admin: `0705196971`

---

## 📄 License

MIT License - Free to use and modify.

Built with 💎 for the Ugandan creator economy.
