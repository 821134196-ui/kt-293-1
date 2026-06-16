from app.models.agent import Agent
from app.models.acd import QueueEntry
from app.strategies.base import RoutingStrategy


class LongestWaitStrategy(RoutingStrategy):
    async def select(
        self,
        entries: list[QueueEntry],
        agents: list[Agent],
    ) -> tuple[QueueEntry | None, Agent | None]:
        if not entries or not agents:
            return None, None
        sorted_entries = sorted(entries, key=lambda e: (e.priority, e.enqueued_at), reverse=False)
        entry = sorted_entries[0]
        agent = agents[0]
        return entry, agent
