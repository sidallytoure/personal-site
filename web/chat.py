"""One chat turn against the Anthropic API, with the limits from intent 03."""

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field

import anthropic

from web import profile as profile_mod
from web.prompt import system_prompt
from web.tools import MAX_TOOL_CALLS, TOOLS, run_tool

MODEL = os.environ.get("CHAT_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("CHAT_EFFORT", "low")
MAX_TOKENS = 2048
MAX_MESSAGE_CHARS = 1000
MAX_TURNS = 12  # messages in one conversation, both roles

# Assistant turns come back from the browser, so each one carries an HMAC over the conversation up to and including it.
# A visitor can't put words in the bot's mouth. Set CHAT_SIGNING_KEY so conversations survive a restart.
SIGNING_KEY = (os.environ.get("CHAT_SIGNING_KEY") or "").encode() or secrets.token_bytes(32)
MAX_VISITORS_TRACKED = 10_000

UNAVAILABLE = "The chatbot is unavailable right now. Please try again later, or reach Abdel-Rhamane through the contact on this page."
DECLINED = "I can't help with that one. Ask me about Abdel-Rhamane's projects, skills, or whether you should work together."


class ChatError(ValueError):
    """A problem with the visitor's request; the message is safe to show."""


def sign(conversation: list[dict]) -> str:
    """HMAC of the conversation so far (roles and text only), ending with an assistant reply."""
    payload = json.dumps([[m["role"], m["content"]] for m in conversation], separators=(",", ":"), ensure_ascii=False)
    return hmac.new(SIGNING_KEY, payload.encode(), hashlib.sha256).hexdigest()


def validate(messages: list) -> list[dict]:
    if not isinstance(messages, list) or not messages:
        raise ChatError("Send at least one message.")
    if len(messages) > MAX_TURNS:
        raise ChatError(f"This conversation is long. Reload the page to start a new one (limit: {MAX_TURNS} messages).")
    clean = []
    for i, m in enumerate(messages):
        if not isinstance(m, dict) or m.get("role") not in ("user", "assistant") or not isinstance(m.get("content"), str):
            raise ChatError("Each message needs a role (user or assistant) and text content.")
        text = m["content"].strip()
        if not text:
            raise ChatError("Messages can't be empty.")
        if len(text) > MAX_MESSAGE_CHARS:
            raise ChatError(f"Please keep each message under {MAX_MESSAGE_CHARS} characters.")
        expected = "user" if i % 2 == 0 else "assistant"
        if m["role"] != expected:
            raise ChatError("Messages must alternate, starting with the visitor.")
        clean.append({"role": m["role"], "content": text})
        if m["role"] == "assistant" and not hmac.compare_digest(str(m.get("sig", "")), sign(clean)):
            raise ChatError("This conversation can't be continued. Reload the page to start a new one.")
    if clean[-1]["role"] != "user":
        raise ChatError("The last message must be the visitor's.")
    return clean


@dataclass
class Limits:
    """In-memory limits. They reset on restart (a known limit, see spec.md)."""

    per_minute: int = int(os.environ.get("CHAT_PER_MINUTE", "6"))
    per_day_per_visitor: int = int(os.environ.get("CHAT_PER_VISITOR_DAY", "40"))
    per_day_total: int = int(os.environ.get("CHAT_PER_DAY", "300"))
    _visitor: dict = field(default_factory=lambda: defaultdict(deque))
    _total: deque = field(default_factory=deque)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def check(self, visitor: str, now: float | None = None) -> str | None:
        """Record a request; return a reason if it must be refused."""
        now = time.time() if now is None else now
        day = now - 86400
        with self._lock:
            while self._total and self._total[0] < day:
                self._total.popleft()
            if len(self._visitor) > MAX_VISITORS_TRACKED:  # spoofed X-Forwarded-For values must not grow memory forever
                for key in [k for k, v in self._visitor.items() if not v or v[-1] < day]:
                    del self._visitor[key]
            hits = self._visitor[visitor]
            while hits and hits[0] < day:
                hits.popleft()
            if len(self._total) >= self.per_day_total:
                if not hits:
                    del self._visitor[visitor]
                return "The chatbot has reached its daily limit. Please come back tomorrow."
            if len(hits) >= self.per_day_per_visitor:
                return "You've reached today's question limit. Please come back tomorrow."
            if sum(1 for t in hits if t > now - 60) >= self.per_minute:
                return "That's a lot of questions at once. Please wait a minute."
            hits.append(now)
            self._total.append(now)
            return None


def _client() -> anthropic.Anthropic:
    return anthropic.Anthropic(timeout=60.0, max_retries=1)


def _param(block):
    """A response block as a request param, unchanged (thinking blocks must go back exactly as they came)."""
    return block.to_dict() if hasattr(block, "to_dict") else dict(block) if isinstance(block, dict) else vars(block)


def answer(messages: list[dict], client=None, profile: dict | None = None) -> dict:
    """Return {"reply", "usage", "model", "tool_calls"} or {"reply": UNAVAILABLE, "error": kind}. Never raises for API problems.

    Runs the tool loop: at most MAX_TOOL_CALLS tool calls, then the model must answer.
    """
    profile = profile or profile_mod.load()
    system = system_prompt(profile)
    convo = list(messages)
    usage_total: dict = {}
    tool_calls: list[dict] = []
    try:
        client = client or _client()
        while True:
            # Once the cap is reached, the next request forbids tools, so one visitor message is at most MAX_TOOL_CALLS + 1 requests.
            capped = {"tool_choice": {"type": "none"}} if len(tool_calls) >= MAX_TOOL_CALLS else {}
            response = client.beta.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                messages=convo,
                tools=TOOLS,
                output_config={"effort": EFFORT},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                **capped,
            )
            for k, v in _usage(response).items():
                usage_total[k] = usage_total.get(k, 0) + v
            uses = [b for b in response.content if getattr(b, "type", None) == "tool_use"]
            if response.stop_reason != "tool_use" or not uses:
                break
            if capped:  # asked not to call tools and called one anyway
                return {"reply": UNAVAILABLE, "error": "tool_loop", "usage": usage_total, "tool_calls": tool_calls}
            convo.append({"role": "assistant", "content": [_param(b) for b in response.content]})
            results = []
            for use in uses:
                if len(tool_calls) >= MAX_TOOL_CALLS:
                    text, is_error = '{"ok": false, "error": "tool call limit reached; answer with what you have"}', True
                else:
                    text, is_error = run_tool(use.name, use.input)
                tool_calls.append({"name": use.name, "input": use.input, "is_error": is_error})
                results.append({"type": "tool_result", "tool_use_id": use.id, "content": text, "is_error": is_error})
            convo.append({"role": "user", "content": results})
    except anthropic.RateLimitError:
        return {"reply": UNAVAILABLE, "error": "rate_limited", "usage": usage_total}
    except anthropic.APIStatusError as e:
        return {"reply": UNAVAILABLE, "error": f"api_status_{e.status_code}", "usage": usage_total}
    except (anthropic.APIConnectionError, anthropic.AnthropicError):
        return {"reply": UNAVAILABLE, "error": "connection", "usage": usage_total}
    if response.stop_reason == "refusal":
        return {"reply": DECLINED, "error": "refusal", "usage": usage_total}
    if response.stop_reason not in ("end_turn", "stop_sequence"):  # e.g. max_tokens: a cut-off preamble is not an answer
        return {"reply": UNAVAILABLE, "error": f"stopped_{response.stop_reason}", "usage": usage_total}
    text = "".join(b.text for b in response.content if getattr(b, "type", None) == "text").strip()
    if not text:
        return {"reply": UNAVAILABLE, "error": f"empty_{response.stop_reason}", "usage": usage_total}
    return {"reply": text, "usage": usage_total, "model": getattr(response, "model", MODEL), "tool_calls": tool_calls}


def _usage(response) -> dict:
    u = getattr(response, "usage", None)
    if u is None:
        return {}
    keys = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    return {k: getattr(u, k, 0) or 0 for k in keys}
