"""Memory layer. Hindsight is the real backend; LocalMemory is an offline fallback for demos."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

BANK_ID = os.getenv("HINDSIGHT_BANK_ID", "oncall-incidents")
MISSION = (
    "You are the long-term memory of an on-call SRE team. Remember incidents, their symptoms, "
    "root causes, which fixes worked, which fixes failed, and how long resolution took."
)


class HindsightMemory:
    """Persistent memory backed by Hindsight (retain / recall / reflect)."""

    name = "hindsight"

    def __init__(self, base_url: str, api_key: str | None = None, bank_id: str = BANK_ID):
        from hindsight_client import Hindsight

        self.client = Hindsight(base_url=base_url, api_key=api_key)
        self.bank_id = bank_id
        try:
            self.client.create_bank(bank_id=bank_id, name="On-call incident memory", mission=MISSION)
        except Exception:
            pass  # bank already exists

    def retain(self, content: str, context: str, tags: list[str] | None = None) -> None:
        self.client.retain(bank_id=self.bank_id, content=content, context=context, tags=tags)

    def recall(self, query: str, limit: int = 5) -> list[str]:
        res = self.client.recall(bank_id=self.bank_id, query=query, budget="mid")
        return [r.text for r in (res.results or [])][:limit]

    def reflect(self, query: str) -> str:
        """Let Hindsight reason over everything it remembers and answer directly."""
        return self.client.reflect(bank_id=self.bank_id, query=query, budget="mid").text


class LocalMemory:
    """Offline fallback: JSON file + keyword overlap. Lets the demo run with no API keys.

    This is NOT a replacement for Hindsight (no fact extraction, no entity graph, no
    temporal reasoning). It exists so the before/after story is reproducible anywhere.
    """

    name = "local-fallback"

    def __init__(self, path: str = ".memory.json"):
        self.path = Path(path)
        self.items: list[dict] = json.loads(self.path.read_text()) if self.path.exists() else []

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return {t for t in re.findall(r"[a-z0-9_]+", text.lower()) if len(t) > 2}

    def retain(self, content: str, context: str, tags: list[str] | None = None) -> None:
        self.items.append({"content": content, "context": context, "tags": tags or []})
        self.path.write_text(json.dumps(self.items, indent=2))

    def recall(self, query: str, limit: int = 5) -> list[str]:
        q = self._tokens(query)
        scored = [(len(q & self._tokens(i["content"])), i["content"]) for i in self.items]
        return [c for s, c in sorted(scored, key=lambda x: -x[0]) if s >= 3][:limit]

    def reflect(self, query: str) -> str:
        return ""

    def reset(self) -> None:
        self.items = []
        self.path.unlink(missing_ok=True)


def get_memory():
    """Use Hindsight when HINDSIGHT_URL is set, otherwise the local fallback."""
    url = os.getenv("HINDSIGHT_URL")
    if url:
        return HindsightMemory(url, os.getenv("HINDSIGHT_API_KEY"))
    return LocalMemory()
