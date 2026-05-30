@echo off
echo ===================================
echo   Telegram Group Manager Bot
echo ===================================
echo.

REM Check if bot_token is set in config.json
python -c "import json,sys; d=json.load(open('config.json')); sys.exit(0 if d.get('bot_token') else 1)" 2>nul
if %errorlevel% neq 0 (
    echo ERROR: No bot_token found in config.json!
    echo.
    echo Please add your bot token to config.json:
    echo   "bot_token": "YOUR_TOKEN_HERE"
    echo.
    echo Get a token from @BotFather on Telegram:
    echo   1. Open Telegram, search for @BotFather
    echo   2. Send /newbot
    echo   3. Copy the token it gives you
    echo.
    pause
    exit /b 1
)

echo Starting bot... Press Ctrl+C to stop.
echo.
python bot.py
pause