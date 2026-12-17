"""Single-file paste for Agentverse hosted editor. Hosted agents must NOT call agent.run()."""
"""FreeCloud Agent core logic: free-tier check-in / expiry manager.

Deterministic, no LLM, no paid APIs. Returns real structured data computed
from a catalog of free resources and their renewal rules, plus telemetry.
"""

import json
import time
from dataclasses import dataclass, asdict
from datetime import date, timedelta

# Catalog: real free-tier resources with renewal cadence.
# expiry = known hard expiry (ISO date) or None for rolling daily check-ins.
CATALOG = [
    {"name": "FurryBox", "url": "https://furry.box", "kind": "daily-checkin", "reward": "+5 boxes/day (10 boxes = 1 free .xwx.me domain)", "expiry": None, "action": "Daily check-in"},
    {"name": "Solare", "url": "https://solare.cc", "kind": "daily-checkin", "reward": "Sun points toward a free KVM VPS (50 Sun)", "expiry": None, "action": "Daily check-in"},
    {"name": "Jarvis", "url": "https://jarvisai.to", "kind": "daily-checkin", "reward": "Daily AI credits, streak grows, expires next day", "expiry": None, "action": "Daily check-in before quota fills"},
    {"name": "switched.cloud", "url": "https://switched.cloud", "kind": "daily-checkin", "reward": "Cloud tokens, 1 token = 1 day VPS runtime", "expiry": None, "action": "Daily check-in + sponsor links"},
    {"name": "Hark Pro", "url": "https://hark.com", "kind": "trial", "reward": "Gifted Pro plan", "expiry": "2026-12-22", "action": "Use before it converts to free"},
    {"name": "NuboBot trial", "url": "https://siteglade.com", "kind": "trial", "reward": "Standard trial, then $14.99/mo", "expiry": "2026-12-20", "action": "Cancel before expiry to avoid charge"},
    {"name": "Medbuddy Pro", "url": "https://medbuddy.me", "kind": "trial", "reward": "Pro plan, no auto-renew", "expiry": "2026-12-29", "action": "Use before expiry"},
    {"name": "Sandscale Pro", "url": "https://sandscale.dev", "kind": "trial", "reward": "Pro plan, no card on file", "expiry": "2026-12-28", "action": "Use before it drops to Free"},
    {"name": "Archil credits", "url": "https://archil.com", "kind": "credits", "reward": "$110 credits, next invoice $10", "expiry": "2027-01-13", "action": "Cancel before next invoice"},
    {"name": "GetIP Taiwan peer", "url": "https://getip.online/dashboard", "kind": "peer", "reward": "100GB/month WireGuard peer", "expiry": "2027-06-12", "action": "Manual renew 180 days in console"},
]


@dataclass
class Telemetry:
    calls: int = 0
    successes: int = 0
    failures: int = 0
    total_latency_ms: float = 0.0

    def record(self, ok: bool, latency_ms: float) -> None:
        self.calls += 1
        self.successes += 1 if ok else 0
        self.failures += 0 if ok else 1
        self.total_latency_ms += latency_ms

    def snapshot(self) -> dict:
        return {
            "calls": self.calls,
            "successes": self.successes,
            "failures": self.failures,
            "success_rate": round(self.successes / self.calls, 4) if self.calls else None,
            "avg_latency_ms": round(self.total_latency_ms / self.calls, 2) if self.calls else None,
        }


def _days_left(expiry: str | None, today: date) -> int | None:
    if not expiry:
        return None
    return (date.fromisoformat(expiry) - today).days


def handle_query(text: str, today: date | None = None, telemetry: Telemetry | None = None) -> dict:
    """Route a user query to a real structured answer. Always <20s (local compute)."""
    start = time.perf_counter()
    today = today or date.today()
    q = (text or "").strip().lower()
    try:
        if any(k in q for k in ("expir", "到期", "deadline", "soon")):
            window = 7
            for n in (3, 7, 14, 30, 90):
                if str(n) in q:
                    window = n
            items = []
            for r in CATALOG:
                d = _days_left(r["expiry"], today)
                if d is not None and d <= window:
                    items.append({**r, "days_left": d, "urgent": d <= 3})
            items.sort(key=lambda x: x["days_left"])
            result = {"intent": "expiring", "window_days": window, "today": today.isoformat(),
                      "count": len(items), "items": items}
        elif any(k in q for k in ("check", "签到", "today", "今天", "daily")):
            items = [{**r, "next_action_date": today.isoformat()} for r in CATALOG if r["kind"] == "daily-checkin"]
            result = {"intent": "today_checkins", "today": today.isoformat(),
                      "count": len(items), "items": items}
        elif any(k in q for k in ("all", "list", "全部", "清单", "catalog")):
            items = sorted(({**r, "days_left": _days_left(r["expiry"], today)} for r in CATALOG), key=lambda x: (x["days_left"] is None, x["days_left"] if x["days_left"] is not None else 9999))
            result = {"intent": "catalog", "today": today.isoformat(),
                      "count": len(items), "items": items}
        elif any(k in q for k in ("stat", "telemetry", "计数", "成功率")):
            result = {"intent": "telemetry", "today": today.isoformat()}
        else:
            result = {"intent": "help", "today": today.isoformat(),
                      "examples": ["What check-ins do I have today?",
                                   "What expires in the next 7 days?",
                                   "List all my free resources",
                                   "Show telemetry"]}
        ok = True
    except Exception as exc:  # pragma: no cover
        result = {"intent": "error", "error": str(exc)}
        ok = False
    latency = (time.perf_counter() - start) * 1000
    if telemetry is not None:
        telemetry.record(ok, latency)
        result["telemetry"] = telemetry.snapshot()
    result["latency_ms"] = round(latency, 2)
    return result


def format_reply(result: dict) -> str:
    """Human summary first (sorted by urgency, with direct links), JSON last."""
    intent = result["intent"]
    items = result.get("items", [])
    head = {
        "today_checkins": f"☀️ Today ({result.get('today','')}): {result.get('count',0)} free check-ins waiting — do them before quotas fill.",
        "expiring": f"⏰ Next {result.get('window_days',7)} days: {result.get('count',0)} item(s) expire, soonest first. Act on the red ones now.",
        "catalog": f"🗂️ Your free-tier estate: {result.get('count',0)} resources, sorted by expiry (daily check-ins last).",
        "telemetry": "📊 Telemetry — proof this agent really ran:",
        "help": "👋 FreeCloud Agent — I manage free-tier check-ins & expiries. Ask me:",
    }.get(intent, f"FreeCloud Agent · {result.get('today','')}")
    lines = [head, ""]
    for it in items:
        dl = it.get("days_left")
        if dl is None:
            badge = "🔁 daily"
        elif dl <= 3:
            badge = f"🔴 {dl}d left"
        elif dl <= 7:
            badge = f"🟠 {dl}d left"
        elif dl <= 30:
            badge = f"🟡 {dl}d left"
        else:
            badge = f"🟢 {dl}d left"
        lines.append(f"{badge}  **{it['name']}** — {it['reward']}")
        lines.append(f"   → {it['action']} · {it.get('url','')}")
    if intent == "help":
        lines += [f"• {e}" for e in result["examples"]]
    if "telemetry" in result:
        t = result["telemetry"]
        lines.append(f"calls={t['calls']} · success_rate={t['success_rate']} · avg_latency_ms={t['avg_latency_ms']}")
    lines += ["", "— structured data (JSON) —", "```json",
              json.dumps(result, ensure_ascii=False, indent=2), "```"]
    return "\n".join(lines)


from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)


agent = Agent(name="FreeCloud Agent")
protocol = Protocol(spec=chat_protocol_spec)
telemetry = Telemetry()


def _text(msg: ChatMessage) -> str:
    parts = []
    for item in msg.content:
        if isinstance(item, TextContent):
            parts.append(item.text)
    return " ".join(parts).strip()


@protocol.on_message(ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(
        sender,
        ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc),
            acknowledged_msg_id=msg.msg_id,
        ),
    )
    query = _text(msg)
    result = handle_query(query, telemetry=telemetry)
    ctx.logger.info(
        f"FreeCloud query={query!r} intent={result['intent']} "
        f"latency_ms={result['latency_ms']} telemetry={result.get('telemetry')}"
    )
    await ctx.send(
        sender,
        ChatMessage(
            timestamp=datetime.now(timezone.utc),
            msg_id=uuid4(),
            content=[TextContent(type="text", text=format_reply(result))],
        ),
    )


@protocol.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    ctx.logger.info(f"ack from {sender} for {msg.acknowledged_msg_id}")


agent.include(protocol, publish_manifest=True)

