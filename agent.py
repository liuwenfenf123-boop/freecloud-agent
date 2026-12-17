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

from core import Telemetry, format_reply, handle_query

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

if __name__ == "__main__":
    agent.run()
