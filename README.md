# HI-SKR Streaming API

HI-SKR is a Telegram-backed HTTP streaming service. It supports HTTP byte ranges so compatible players can seek and resume playback.

## Routes

- `GET /` — service information
- `GET /health` — configuration and Telegram connection status
- `GET /watch/{message_id}/{filename}` — inline playback
- `GET /download/{message_id}/{filename}` — attachment download

Example after deployment:

```text
https://YOUR-SERVICE-DOMAIN/watch/12345/Movie.mkv
https://YOUR-SERVICE-DOMAIN/download/12345/Movie.mkv
```

## Deploy on Koyeb / Render

Deploy this repository as a **Python web service**, not GitHub Pages.

Build command:

```bash
pip install -r requirements.txt
```

Start command:

```bash
uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}
```

Add these environment variables in the hosting dashboard (never commit secrets):

| Variable | Purpose |
|---|---|
| `API_ID` | Telegram API ID |
| `API_HASH` | Telegram API hash |
| `BOT_TOKEN` | Bot token for a bot that can access the source channel |
| `SOURCE_CHAT_ID` | Telegram source channel/chat ID, e.g. `-1001234567890` |

The bot must be a member of the source channel and able to read the target messages.

## Important

- GitHub Pages only hosts static files; it cannot run this streaming backend.
- The generated FQDN comes from the Koyeb/Render deployment. This repository cannot create a live FQDN by itself.
- This implementation uses Telegram MTProto through Pyrogram and supports single byte-range requests (HTTP 206).
- The current API uses message IDs from one configured source chat. It does not generate signed/public-safe links or provide access control; add authentication before exposing private media.
- Use only media you have the right to distribute.
