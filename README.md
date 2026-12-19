# Oncall Memory Agent

An incident response agent that remembers how your team fixed things. Built for HackwithHyderabad 4.0 ("AI Agents That Learn Using Hindsight"), Engineering & DevOps track: **Incident Response Agent**.

## The problem

When production is down at 2 AM, the on-call engineer starts from zero. The fix is usually buried in a post-mortem from two months ago that nobody remembers. Teams repeat the same failed first moves (restart the pods, scale up, roll back) on incidents they have already solved.

## What it does

1. **Learns**: every resolved incident (symptoms, root cause, the fix that worked, the fixes that failed, time to resolve) is retained in Hindsight.
2. **Triages**: when a new alert fires, the agent recalls similar past incidents and writes a brief: likely root cause, what to try first, and what to skip because it failed before.
3. **Improves**: each resolution is retained, so the next brief for the same class of alert is sharper.

## Demo (60 seconds, no API keys needed)

```bash
pip install -r requirements.txt
python demo.py
```

The demo fires the same alert three times:

| Step | Memory | Agent output |
|---|---|---|
| 1. Day one | 0 incidents | Generic checklist: check deploys, look at dashboards, page the owner |
| 2. Three months later | 5 post-mortems | Recalls INC-1042 and INC-1067: pgbouncer pool exhausted by the analytics-export job; do not restart or scale checkout-api, that failed before |
| 3. After tonight's fix | 6 post-mortems | Also recalls tonight's 6-minute fix: pause the cron, `pgbouncer RELOAD` |

Time to resolve in the data goes 47 min, 21 min, 6 min as memory accumulates.

## How Hindsight memory is used

All memory access is in [`memory.py`](memory.py), in the `HindsightMemory` class:

| Hindsight call | Where | Why |
|---|---|---|
| `create_bank(mission=...)` | startup | One bank per team, with a mission telling Hindsight to focus on symptoms, root causes, working and failed fixes |
| `retain(content, context, tags)` | `OncallAgent.learn` | Stores each post-mortem; tagged by service so memory can be scoped |
| `recall(query)` | `OncallAgent.triage` | Finds past incidents similar to the live alert |
| `reflect(query)` | `OncallAgent.triage` | Lets Hindsight reason across all incidents and answer directly when no LLM key is set |

Without memory the agent can only give the generic checklist. With memory it names the root cause and the fix. Memory is the product.

## Run with Hindsight and an LLM

```bash
export HINDSIGHT_URL=<your Hindsight Cloud or self-hosted URL>
export HINDSIGHT_API_KEY=<key>
export GROQ_API_KEY=<key>          # optional, for LLM-written briefs
python cli.py learn data/incidents.json
python cli.py triage "checkout-api 503 rate 11%, pgbouncer no more connections allowed"
```

If `HINDSIGHT_URL` is not set, the agent uses `LocalMemory`, a small JSON and keyword-overlap fallback so the demo runs anywhere. It is a stand-in, not a replacement: it has no fact extraction, entity graph or temporal reasoning.

## Status

- Verified: `python demo.py` runs end to end on the local fallback and produces the output above.
- Not yet verified: the Hindsight Cloud and Groq paths. They are written against the installed `hindsight-client` SDK signatures but have not been run against a live instance, because no API keys were available at build time. Run the commands above with your keys before the live demo.

## Layout

```
agent.py      OncallAgent: learn() and triage()
memory.py     HindsightMemory (real) and LocalMemory (offline fallback)
demo.py       Before and after story
cli.py        learn / triage commands
data/         Synthetic but realistic incident post-mortems
```
