import math
import os
import re
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pyrogram import Client

API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SOURCE_CHAT_ID = os.getenv("SOURCE_CHAT_ID", "")
CHUNK_SIZE = 1024 * 1024

client = Client(
    "hi_skr_stream",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    in_memory=True,
) if API_ID and API_HASH and BOT_TOKEN else None


@asynccontextmanager
async def lifespan(app: FastAPI):
    if client:
        await client.start()
    yield
    if client and client.is_connected:
        await client.stop()


app = FastAPI(title="HI-SKR Streaming API", version="1.0.0", lifespan=lifespan)


@app.get("/")
async def root():
    return {
        "service": "HI-SKR Streaming API",
        "status": "online",
        "routes": ["/health", "/watch/{message_id}/{filename}", "/download/{message_id}/{filename}"],
    }


@app.get("/health")
async def health():
    configured = bool(client and SOURCE_CHAT_ID)
    return JSONResponse(
        {"status": "ready" if configured else "needs_configuration",
         "telegram_connected": bool(client and client.is_connected),
         "source_chat_configured": bool(SOURCE_CHAT_ID)},
        status_code=200 if configured and client and client.is_connected else 503,
    )


def parse_range(value: str | None, size: int):
    if not value:
        return 0, size - 1, False
    match = re.fullmatch(r"bytes=(\\d*)-(\\d*)", value.strip())
    if not match:
        raise HTTPException(416, "Invalid Range header", headers={"Content-Range": f"bytes */{size}"})
    first, last = match.groups()
    if not first and not last:
        raise HTTPException(416, "Invalid Range header", headers={"Content-Range": f"bytes */{size}"})
    if not first:
        length = min(int(last), size)
        start, end = size - length, size - 1
    else:
        start = int(first)
        end = min(int(last), size - 1) if last else size - 1
    if start >= size or end < start:
        raise HTTPException(416, "Range not satisfiable", headers={"Content-Range": f"bytes */{size}"})
    return start, end, True


async def stream_file(message_id: int, filename: str, request: Request, disposition: str):
    if not client or not client.is_connected or not SOURCE_CHAT_ID:
        raise HTTPException(503, "Telegram is not configured. Set API_ID, API_HASH, BOT_TOKEN and SOURCE_CHAT_ID.")
    try:
        message = await client.get_messages(SOURCE_CHAT_ID, message_id)
    except Exception as exc:
        raise HTTPException(502, f"Could not retrieve Telegram message: {type(exc).__name__}") from exc
    media = message.document or message.video or message.audio or message.animation
    if not media:
        raise HTTPException(404, "No streamable media found in this Telegram message.")

    size = media.file_size
    start, end, partial = parse_range(request.headers.get("range"), size)
    first_chunk = start // CHUNK_SIZE
    skip = start % CHUNK_SIZE
    count = math.ceil((end - first_chunk * CHUNK_SIZE + 1) / CHUNK_SIZE)

    async def body():
        sent = 0
        index = 0
        async for chunk in client.stream_media(message, offset=first_chunk, limit=count):
            if index == 0 and skip:
                chunk = chunk[skip:]
            remaining = end - start + 1 - sent
            if remaining <= 0:
                break
            chunk = chunk[:remaining]
            if chunk:
                yield chunk
                sent += len(chunk)
            index += 1
            if sent >= end - start + 1:
                break

    mime = getattr(media, "mime_type", None) or "application/octet-stream"
    safe_name = quote(filename or getattr(media, "file_name", None) or f"{message_id}.bin")
    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(end - start + 1),
        "Content-Disposition": f'{disposition}; filename="{safe_name}"',
        "Cache-Control": "no-store",
    }
    if partial:
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    return StreamingResponse(body(), status_code=206 if partial else 200, media_type=mime, headers=headers)


@app.api_route("/watch/{message_id}/{filename:path}", methods=["GET", "HEAD"])
async def watch(message_id: int, filename: str, request: Request):
    if request.method == "HEAD":
        raise HTTPException(405, "Use GET for streaming.")
    return await stream_file(message_id, filename, request, "inline")


@app.api_route("/download/{message_id}/{filename:path}", methods=["GET", "HEAD"])
async def download(message_id: int, filename: str, request: Request):
    if request.method == "HEAD":
        raise HTTPException(405, "Use GET for downloading.")
    return await stream_file(message_id, filename, request, "attachment")
