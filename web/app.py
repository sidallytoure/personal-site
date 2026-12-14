"""The portfolio site: page, profile, chat, and the two labs."""

import json
import logging
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from labs import fairsplit, mixfinder
from web import chat
from web import profile as profile_mod

STATIC = Path(__file__).resolve().parent / "static"
log = logging.getLogger("site")

app = FastAPI(title="Abdel-Rhamane Sidally Toure", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.state.limits = chat.Limits()
app.state.answer = chat.answer  # tests swap in a fake, so no test is ever billed


MAX_BODY_BYTES = 64 * 1024  # a full 12-message conversation is under 16 KB


def visitor_id(request: Request) -> str:
    # Railway's edge appends the address it saw to X-Forwarded-For, so the RIGHTMOST entry is the one a client can't forge.
    # (The leftmost is whatever the client sent; PR #4 review.) The daily total cap remains the backstop.
    forwarded = [part.strip() for part in request.headers.get("x-forwarded-for", "").split(",") if part.strip()]
    return forwarded[-1] if forwarded else (request.client.host if request.client else "unknown")


async def read_json(request: Request):
    """The parsed body, or None for anything unusable: too large, not JSON, or nested deep enough to raise RecursionError."""
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > MAX_BODY_BYTES:
        return None
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY_BYTES:
            return None
    try:
        return json.loads(body)
    except (ValueError, RecursionError):
        return None


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/lab/split")
def split_page():
    return FileResponse(STATIC / "split.html")


@app.get("/lab/mix")
def mix_page():
    return FileResponse(STATIC / "mix.html")


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api/profile")
def get_profile():
    return profile_mod.load()


@app.post("/api/chat")
async def post_chat(request: Request):
    body = await read_json(request)
    if body is None:
        return JSONResponse({"error": "Send JSON: {\"messages\": [...]}, under 64 KB."}, status_code=400)
    try:
        messages = chat.validate(body.get("messages") if isinstance(body, dict) else None)
    except chat.ChatError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    if app.state.answer is chat.answer and not os.environ.get("ANTHROPIC_API_KEY"):
        return JSONResponse({"reply": chat.UNAVAILABLE}, status_code=503)
    refused = app.state.limits.check(visitor_id(request))
    if refused:
        return JSONResponse({"error": refused}, status_code=429)
    result = await run_in_threadpool(app.state.answer, messages)  # the SDK is synchronous; don't block other visitors
    if result.get("error"):
        log.warning("chat error: %s", result["error"])  # the kind only; never the key or the visitor's text
        return {"reply": result["reply"]}  # no signature: a failed turn can't become part of the conversation
    return {"reply": result["reply"], "sig": chat.sign(messages + [{"role": "assistant", "content": result["reply"]}])}


@app.post("/api/split")
async def post_split(request: Request):
    body = await _json(request)
    if body is None:
        return {"ok": False, "error": "Send JSON."}
    return fairsplit.split(body.get("people"), body.get("items"), body.get("tax", "0"), body.get("tip_percent", "0"))


@app.post("/api/mix")
async def post_mix(request: Request):
    body = await _json(request)
    if body is None:
        return {"ok": False, "error": "Send JSON."}
    tracks = body.get("tracks")
    if not isinstance(tracks, list) or len(tracks) > 200:
        return {"ok": False, "error": "Send a list of up to 200 tracks."}
    return mixfinder.run(tracks, str(body.get("current", "")))


async def _json(request: Request) -> dict | None:
    body = await read_json(request)
    return body if isinstance(body, dict) else None


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
