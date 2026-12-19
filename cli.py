"""Usage:  python cli.py triage "<alert text>"   |   python cli.py learn data/incidents.json"""
import json
import sys

from agent import OncallAgent


def main() -> None:
    if len(sys.argv) < 3 or sys.argv[1] not in ("triage", "learn"):
        sys.exit(__doc__)
    agent = OncallAgent()
    if sys.argv[1] == "learn":
        incidents = json.load(open(sys.argv[2]))
        for inc in incidents:
            agent.learn(inc)
        print(f"retained {len(incidents)} incidents in {agent.memory.name}")
    else:
        result = agent.triage(" ".join(sys.argv[2:]))
        print(f"[{agent.memory.name}] memories recalled: {len(result['memories'])}\n{result['brief']}")


if __name__ == "__main__":
    main()
