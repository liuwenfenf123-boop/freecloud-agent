# FreeCloud Agent

A free-tier resource check-in & expiry manager you can talk to on **ASI:One** via Fetch.ai **Agentverse** (Agent Chat Protocol). Built for Merry Shipmas — Fetch.ai main challenge only. No paid services, no card, no LLM API key required: answers are deterministic structured data computed in <1s.

## What it does

Ask it:
- `What check-ins do I have today?` → today's daily check-in list with rewards and actions
- `What expires in the next 7 days?` → trials/credits expiring soon, sorted, with days left and cancel/use actions (windows: 3/7/14/30/90 days)
- `List all my free resources` → full catalog with days left
- `Show telemetry` → verifiable counters: calls, successes, failures, success rate, avg latency

Every reply includes human-readable lines **plus a JSON block** with the same structured data and a telemetry snapshot, so judges can verify real results, not text advice.

## Architecture

```
ASI:One / Agentverse Chat
        │  ChatMessage (Agent Chat Protocol 0.3.0)
        ▼
agent.py  ── ack first, then handle ──►  core.py handle_query()
        │                                   │ intent routing (EN + 中文 keywords)
        │                                   │ catalog + date math (days_left)
        │                                   │ Telemetry.record(ok, latency)
        ▼                                   ▼
ChatMessage(TextContent)  ◄── format_reply(): lines + JSON + telemetry
        │
        └─ ctx.logger.info(...)  # log proof of real runs
```

- `core.py` — pure logic, zero dependencies, unit-tested (`tests/test_core.py`)
- `agent.py` — uAgents wrapper, Chat Protocol, `publish_manifest=True`
- `hosted_agent.py` — single-file paste for the Agentverse hosted editor (no `agent.run()`)
- `docs/index.html` — static live demo (GitHub Pages), same catalog logic in JS

## Run locally

```bash
python3 -m venv .venv && .venv/bin/pip install uagents
.venv/bin/python agent.py          # local agent
python3 tests/test_core.py         # core tests, no deps
```

## Deploy on Agentverse (free, hosted)

1. Sign up / log in at agentverse.ai with your email.
2. Agents → Launch an Agent → Hosted Agent, name it `FreeCloud Agent`.
3. Paste `hosted_agent.py` into the editor (do not add `agent.run()`).
4. Start the agent; it registers in the Almanac. Use **Chat with Agent** to test the example prompts above.
5. Copy the agent's public profile / ASI:One direct link for submission.

Official docs: https://docs.agentverse.ai/documentation/getting-started/enable-chat-protocol

## Telemetry & logs

Counters live in-process (`Telemetry` in core.py): calls, successes, failures, success rate, average latency. Each query logs one line with intent, latency and the telemetry snapshot via `ctx.logger.info`, matching the counters returned to the user.

## Honest scope

Catalog dates are the builder's real free-tier estate (trials, credits, daily check-ins). The agent computes from that catalog; it does not log into third-party sites or perform check-ins itself. Shelled/Nebius were not used (paid); this project is Fetch.ai only, open-source self-hosted code.

## V3 upgrade (2026-12-17, peer-feedback driven)
- Replies lead with a human summary sorted by urgency (🔴≤3d 🟠≤7d 🟡≤30d 🟢>30d 🔁daily), each item with a direct action link; JSON payload follows for verification.
- Catalog items now carry official `url`s; full catalog sorted by expiry.
- Demo page rebuilt: gradient hero, live stat cards (check-ins today / expiring in 7d / tracked / avg latency), 4 question buttons, result cards with countdown bars + direct links, JSON folded in `<details>`, mobile responsive, zero external dependencies. Opens on the expiring view so judges see real data immediately.
- `hosted_agent.py` regenerated from the same core (single-file Agentverse paste, no `agent.run()` call).
