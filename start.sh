#!/bin/bash
set -e

python discord-bot/bot.py &
BOT_PID=$!

node --enable-source-maps artifacts/api-server/dist/index.mjs &
API_PID=$!

wait $BOT_PID $API_PID
