"""60-second story: the same alert, before and after the agent has memory."""
import json
from pathlib import Path

from agent import OncallAgent

ALERT = "checkout-api HTTP 503 rate 11%, p99 latency > 4s, pgbouncer no more connections allowed"


def show(title: str, result: dict) -> None:
    print(f"\n{'=' * 72}\n{title}\n{'=' * 72}")
    print(f"memories recalled: {len(result['memories'])}")
    print(result["brief"])


def main() -> None:
    agent = OncallAgent()
    print(f"memory backend: {agent.memory.name}")
    if hasattr(agent.memory, "reset"):
        agent.memory.reset()  # start the local demo from a blank slate

    print(f"\nLIVE ALERT: {ALERT}")
    show("1) Day one: no memory. The agent is generic.", agent.triage(ALERT))

    incidents = json.loads((Path(__file__).parent / "data" / "incidents.json").read_text())
    for inc in incidents:
        agent.learn(inc)
    print(f"\n... team resolves {len(incidents)} incidents over three months; each post-mortem is retained ...")

    show("2) Three months later: same alert. The agent knows what worked and what to skip.", agent.triage(ALERT))

    agent.learn({
        "id": "INC-1101", "date": "2026-12-19", "service": "checkout-api", "alert": ALERT,
        "symptoms": "pgbouncer pool exhausted again during the 02:00 UTC cron window",
        "root_cause": "analytics-export job, third occurrence",
        "fix": "Paused analytics-export cron and ran pgbouncer RELOAD; moved the job to a read replica permanently",
        "failed_fixes": [], "ttr_minutes": 6,
    })
    show("3) After tonight's fix is retained: the agent now leads with the 6-minute resolution.", agent.triage(ALERT))


if __name__ == "__main__":
    main()
