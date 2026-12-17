"""Single-file paste for Agentverse hosted editor. Do not add agent.run()."""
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
    {"name": "FurryBox", "kind": "daily-checkin", "reward": "+5 boxes/day (10 boxes = 1 free .xwx.me domain)", "expiry": None, "action": "Daily check-in"},
    {"name": "Solare", "kind": "daily-checkin", "reward": "Sun points toward a free KVM VPS (50 Sun)", "expiry": None, "action": "Daily check-in"},
    {"name": "Jarvis", "kind": "daily-checkin", "reward": "Daily AI credits, streak grows, expires next day", "expiry": None, "action": "Daily check-in before quota fills"},
    {"name": "switched.cloud", "kind": "daily-checkin", "reward": "Cloud tokens, 1 token = 1 day VPS runtime", "expiry": None, "action": "Daily check-in + sponsor links"},
    {"name": "Hark Pro", "kind": "trial", "reward": "Gifted Pro plan", "expiry": "2026-12-22", "action": "Use before it converts to free"},
    {"name": "NuboBot trial", "kind": "trial", "reward": "Standard trial, then $14.99/mo", "expiry": "2026-12-20", "action": "Cancel before expiry to avoid charge"},
    {"name": "Medbuddy Pro", "kind": "trial", "reward": "Pro plan, no auto-renew", "expiry": "2026-12-29", "action": "Use before expiry"},
    {"name": "Sandscale Pro", "kind": "trial", "reward": "Pro plan, no card on file", "expiry": "2026-12-28", "action": "Use before it drops to Free"},
    {"name": "Archil credits", "kind": "credits", "reward": "$110 credits, next invoice $10", "expiry": "2027-01-13", "action": "Cancel before next invoice"},
    {"name": "GetIP Taiwan peer", "kind": "peer", "reward": "100GB/month WireGuard peer", "expiry": "2027-06-12", "action": "Manual renew 180 days in console"},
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
            items = [{**r, "days_left": _days_left(r["expiry"], today)} for r in CATALOG]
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
    lines = [f"FreeCloud Agent · {result.get('today', '')} · intent={result['intent']}"]
    for it in result.get("items", []):
        dl = it.get("days_left")
        suffix = f" · {dl} days left" if dl is not None else ""
        lines.append(f"- {it['name']}: {it['reward']} → {it['action']}{suffix}")
    if result["intent"] == "help":
        lines.append("Try: " + " | ".join(result["examples"]))
    if "telemetry" in result:
        t = result["telemetry"]
        lines.append(f"Telemetry: calls={t['calls']} success_rate={t['success_rate']} avg_latency_ms={t['avg_latency_ms']}")
    lines.append("```json\n" + json.dumps(result, ensure_ascii=False, indent=2) + "\n```")
    return "\n".join(lines)


"""FreeCloud Agent — Agentverse hosted agent (Chat Protocol / ASI:One).

Paste this file (plus core.py contents inlined by build_hosted.py into
hosted_agent.py) into the Agentverse hosted-agent editor. Hosted agents
must NOT call agent.run() — Agentverse runs them.

For local run:  pip install uagents && python agent.py
"""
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

