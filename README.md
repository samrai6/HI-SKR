# HI-SKR Streaming App

A mobile-friendly web player and Telegram-backed HTTP streaming service.

## Deploy

Deploy this repository as a Python web service on Koyeb (not as a static Netlify site).

Build command: `pip install -r requirements.txt`

Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

Set these environment variables in the hosting dashboard: `API_ID`, `API_HASH`, `BOT_TOKEN`, `SOURCE_CHAT_ID`.

The bot must be a member of the source chat and able to read the target message.

## Routes

- `/` — SKR Stream web player
- `/health` — server and Telegram configuration status
- `/watch/{message_id}/{filename}` — HTTP video stream (supports byte ranges)
- `/download/{message_id}/{filename}` — file download

Deploy frontend and backend together. Netlify static hosting cannot run the Telegram streaming backend by itself.

Do not expose private media publicly without authentication or signed, expiring links. Use only media you have permission to distribute. Streaming performance depends on Telegram, hosting and network conditions; buffering-free playback cannot be guaranteed.