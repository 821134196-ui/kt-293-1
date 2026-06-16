from app.models.agent import Agent
from app.models.acd import QueueEntry
from app.strategies.base import RoutingStrategy


class MostIdleStrategy(RoutingStrategy):
    async def select(
        self,
        entries: list[QueueEntry],
        agents: list[Agent],
    ) -> tuple[QueueEntry | None, Agent | None]:
        if not entries or not agents:
            return None, None
        entry = entries[0]
        sorted_agents = sorted(agents, key=lambda a: a.total_idle_seconds, reverse=True)
        agent = sorted_agents[0]
        return entry, agent
