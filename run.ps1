Write-Host "===================================" -ForegroundColor Cyan
Write-Host "  Telegram Group Manager Bot" -ForegroundColor Cyan
Write-Host "===================================" -ForegroundColor Cyan
Write-Host ""

# Check if bot_token is set in config.json
$config = Get-Content "config.json" -Raw | ConvertFrom-Json
if (-not $config.bot_token) {
    Write-Host "ERROR: No bot_token found in config.json!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please add your bot token to config.json:"
    Write-Host '  "bot_token": "YOUR_TOKEN_HERE"'
    Write-Host ""
    Write-Host "Get a token from @BotFather on Telegram:"
    Write-Host "  1. Open Telegram, search for @BotFather"
    Write-Host "  2. Send /newbot"
    Write-Host "  3. Copy the token it gives you"
    exit 1
}

Write-Host "Starting bot... Press Ctrl+C to stop." -ForegroundColor Green
Write-Host ""
python bot.py