"""The portfolio site: page, profile and chat."""

import logging
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from web import chat
from web import profile as profile_mod

STATIC = Path(__file__).resolve().parent / "static"
log = logging.getLogger("site")

app = FastAPI(title="Abdel-Rhamane Sidally Toure", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.state.limits = chat.Limits()
app.state.answer = chat.answer  # tests swap in a fake, so no test is ever billed


def visitor_id(request: Request) -> str:
    # Railway sets X-Forwarded-For; the first address is the visitor. A visitor can spoof it, so the daily total cap is the backstop.
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api/profile")
def get_profile():
    return profile_mod.load()


@app.post("/api/chat")
async def post_chat(request: Request):
    try:
        body = await request.json()
    except ValueError:
        return JSONResponse({"error": "Send JSON: {\"messages\": [...]}."}, status_code=400)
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


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
