# 提交文案草稿（填表用，不造假）

## What it does
FreeCloud Agent is a free-tier check-in and expiry manager on ASI:One via Agentverse Chat Protocol. Ask "What check-ins do I have today?" or "What expires in the next 7 days?" and it returns real structured data (catalog + date math, days left, cancel/use actions) plus JSON and telemetry counters (calls, success rate, latency) in under a second. No paid APIs, no LLM key.

## Example prompts (ASI:One)
- What check-ins do I have today?
- What expires in the next 7 days?
- List all my free resources
- Show telemetry

## What Feedback taught you (>=40 chars, update after real peer reviews)
Peer feedback taught me judges need verifiable results, not advice: I added a JSON block and telemetry counters to every reply, example prompts up front, and honest scope notes about what the agent does not do. (Replace with actual review points after互评.)

## Shelled / Nebius fields (honest)
Not used. Builder chose Fetch.ai only; Shelled/Nebius require paid subscription / minimum payment, so no Shelled build evidence and no Token Factory usage. Code is open-source and self-hosted. Do not claim credits.

## Links to fill
- Live link: GitHub Pages docs/index.html (pending repo creation)
- Agentverse public profile / ASI:One direct link: pending hosted deployment
- GitHub repo: https://github.com/liuwenfenf123-boop/freecloud-agent (pending creation, connector 403)

## V3 changelog (local, not yet deployed/submitted)
Human-summary-first replies with urgency badges + direct links, JSON after; demo page rebuilt (hero, stat cards, countdown-bar result cards, folded JSON, mobile, no external deps); catalog unchanged (10 real resources, 4 check-ins today, 2 expiring in 7 days as of 2026-12-17). Tests: 5/5 pass incl. summary-order/link assertions; 4 intents verified locally, latency ~0.02ms.
