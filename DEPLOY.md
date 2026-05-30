# 🚀 How to Host Your Telegram Bot 24/7 for Free

## Option 1: Railway (Easiest — Recommended for Beginners)

Railway gives you **$5/month free credit**, which is more than enough for a bot like this.

### Steps:

1. **Create a GitHub repository**
   - Initialize git in your project folder:
     ```bash
     git init
     git add .
     git commit -m "Initial commit"
     ```
   - Create a new repo on [github.com](https://github.com/new) and push:
     ```bash
     git remote add origin https://github.com/YOUR_USERNAME/telegram-bot.git
     git branch -M main
     git push -u origin main
     ```

2. **Deploy on Railway**
   - Go to [railway.app](https://railway.app) and sign up with GitHub
   - Click **"New Project" → "Deploy from GitHub Repo"**
   - Select your repository
   - Railway will auto-detect the `Dockerfile` and deploy

3. **Set your bot token as an environment variable**
   - In Railway dashboard → your service → **Variables** tab
   - Add: `bot_token` = `YOUR_BOT_TOKEN_HERE`
   - Also set `PYTHONUNBUFFERED=1` for real-time logs

4. **Enable persistent storage** (for config.json)
   - In Railway → your service → **Settings → Volume**
   - Mount path: `/app`
   - This keeps `config.json` alive across redeploys

5. **Done!** Your bot is now running 24/7. Railway auto-deploys on every git push.

---

## Option 2: Oracle Cloud Free Tier (Best Long-Term — Truly Free Forever)

Oracle Cloud gives you an **always-free Virtual Machine** — no credit card charges, no time limit.

### Steps:

1. **Sign up at [cloud.oracle.com](https://cloud.oracle.com)**
   - You need a credit card for verification (won't be charged)
   - Choose **"Always Free"** tier

2. **Create a VM Instance**
   - Go to **Compute → Instances → Create Instance**
   - Choose **"Canonical Ubuntu"** or **"Oracle Linux"**
   - Select **"VM.Standard.A1.Flex"** (ARM — always free, up to 4 OCPUs / 24GB RAM)
   - Or **"VM.Standard.E2.1.Micro"** (AMD — always free, 1 OCPU / 1GB RAM)
   - Create an SSH key pair (or upload one)
   - Click **Create**

3. **Connect to your VM**
   ```bash
   ssh -i your-key.pem ubuntu@YOUR_VM_IP
   ```

4. **Install Python and dependencies**
   ```bash
   sudo apt update && sudo apt upgrade -y
   sudo apt install python3 python3-pip git -y
   ```

5. **Clone your bot**
   ```bash
   git clone https://github.com/YOUR_USERNAME/telegram-bot.git
   cd telegram-bot
   pip3 install -r requirements.txt
   ```

6. **Set up as a service (auto-restart on crash/reboot)**
   ```bash
   sudo nano /etc/systemd/system/telegram-bot.service
   ```
   Paste this (adjust paths):
   ```ini
   [Unit]
   Description=Telegram Bot
   After=network.target

   [Service]
   Type=simple
   User=ubuntu
   WorkingDirectory=/home/ubuntu/telegram-bot
   ExecStart=/usr/bin/python3 -u bot.py
   Restart=always
   RestartSec=10

   [Install]
   WantedBy=multi-user.target
   ```

   Then enable and start:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable telegram-bot
   sudo systemctl start telegram-bot
   ```

7. **Useful commands**
   ```bash
   sudo systemctl status telegram-bot    # Check status
   sudo systemctl restart telegram-bot   # Restart
   sudo journalctl -u telegram-bot -f    # View live logs
   ```

8. **Done!** Your bot runs 24/7, auto-restarts on crash, and survives reboots.

---

## Option 3: Koyeb (Simple, But Sleeps After Inactivity)

Free tier runs a **Nano instance** but it may sleep when idle.

### Steps:

1. Go to [koyeb.com](https://koyeb.com) and sign up
2. Click **"Create App" → "Docker"**
3. Connect your GitHub repo
4. The Dockerfile will be detected automatically
5. Set environment variables:
   - `bot_token` = `YOUR_BOT_TOKEN`
6. Deploy

> ⚠️ Koyeb free tier may sleep the bot. Not ideal for 24/7.

---

## Option 4: Fly.io (Free Allowance, Limited Hours)

### Steps:

1. Install Fly CLI:
   ```bash
   curl -L https://fly.io/install.sh | sh
   ```
2. Authenticate:
   ```bash
   fly auth signup
   ```
3. Launch:
   ```bash
   fly launch
   ```
   (Select "Dockerfile" when prompted)
4. Deploy:
   ```bash
   fly deploy
   ```
5. Set secrets:
   ```bash
   fly secrets set bot_token=YOUR_BOT_TOKEN
   ```

> ⚠️ Free tier includes 3 shared-VMs with ~160 hours/month. For a bot this may be tight.

---

## My Recommendation

| Your Situation | Best Choice |
|---|---|
| **Easiest setup, don't want to manage a server** | Railway |
| **Want it truly free forever, don't mind SSH setup** | Oracle Cloud Free Tier |
| **Just testing / experimenting** | Koyeb or Fly.io |

---

## ⚠️ Important Notes for Your Bot

1. **`config.json` persistence**: Your bot reads/writes `config.json` for invite tracking, admin IDs, etc. Make sure whichever platform you use either:
   - Uses a **persistent volume** (Railway), or
   - Has a persistent filesystem (Oracle Cloud VPS)

2. **`gif/` folder**: If you use the auto-post GIF feature, upload the `gif/` folder to your repo or mount it as a volume.

3. **Bot token security**: Never commit your bot token to Git. Use environment variables:
   - Railway: Set in Variables tab
   - Oracle Cloud: Export in the systemd service or use a `.env` file (add `.env` to `.gitignore`)

4. **Privacy mode**: Remember to disable privacy mode in @BotFather so the bot can read group messages.

---

## Quick Start (Railway — Fastest Path)

```bash
# 1. Initialize git in your project
cd Telegram
git init
echo ".env" >> .gitignore
echo "config.json" >> .gitignore
git add .
git commit -m "Ready for deployment"

# 2. Create repo on GitHub, then:
git remote add origin https://github.com/YOUR_USERNAME/telegram-bot.git
git push -u origin main

# 3. Go to railway.app → New Project → Deploy from GitHub
# 4. Add environment variable: bot_token = YOUR_TOKEN
# 5. Done!