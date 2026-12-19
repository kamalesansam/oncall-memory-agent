"""On-call incident agent: recalls how similar incidents were fixed, and learns from every resolution."""
from __future__ import annotations

import os

from memory import get_memory

SYSTEM = (
    "You are an on-call SRE copilot. Given a live alert and memories of past incidents, write a "
    "short triage brief: likely root cause, the fix to try first, fixes that FAILED before and "
    "should be skipped, and expected time to resolve. Only use the memories provided. If there "
    "are none, say you have no history and give generic first steps."
)

GENERIC = (
    "No history for this kind of alert. Generic first steps:\n"
    "  1. Check recent deploys and roll back if one lines up with the alert.\n"
    "  2. Look at dashboards for the affected service and its dependencies.\n"
    "  3. Page the service owner."
)


class OncallAgent:
    def __init__(self, memory=None):
        self.memory = memory or get_memory()

    # ---- learning -------------------------------------------------------
    def learn(self, incident: dict) -> None:
        """Store a resolved incident (a post-mortem) in long-term memory."""
        failed = "; ".join(incident.get("failed_fixes", [])) or "none"
        content = (
            f"Incident {incident['id']} on {incident['date']} in service {incident['service']}. "
            f"Alert: {incident['alert']}. Symptoms: {incident['symptoms']}. "
            f"Root cause: {incident['root_cause']}. "
            f"Fix that worked: {incident['fix']}. Fixes that were tried and failed: {failed}. "
            f"Time to resolve: {incident['ttr_minutes']} minutes."
        )
        self.memory.retain(content, context="incident post-mortem", tags=[incident["service"]])

    # ---- triage ---------------------------------------------------------
    def triage(self, alert: str) -> dict:
        """Brief the on-call engineer on a live alert using what the team has seen before."""
        memories = self.memory.recall(f"Past incidents similar to: {alert}")
        if not memories:
            return {"memories": [], "brief": GENERIC}
        brief = self._llm(alert, memories) or self.memory.reflect(
            f"A new alert fired: {alert}. Based on past incidents, what is the likely root cause, "
            "what fix should we try first, and which fixes failed before?"
        ) or self._template(memories)
        return {"memories": memories, "brief": brief}

    def _llm(self, alert: str, memories: list[str]) -> str:
        key = os.getenv("GROQ_API_KEY")
        if not key:
            return ""
        try:
            from groq import Groq

            mem = "\n".join(f"- {m}" for m in memories)
            out = Groq(api_key=key).chat.completions.create(
                model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": f"Live alert: {alert}\n\nMemories:\n{mem}"},
                ],
                temperature=0.2,
            )
            return out.choices[0].message.content or ""
        except Exception as exc:  # LLM is optional; never block triage on it
            print(f"[warn] LLM unavailable ({exc}); falling back to memory-only brief")
            return ""

    @staticmethod
    def _template(memories: list[str]) -> str:
        lines = [f"Seen this before ({len(memories)} related incident(s)). Most relevant first:"]
        lines += [f"  {i}. {m}" for i, m in enumerate(memories, 1)]
        return "\n".join(lines)
