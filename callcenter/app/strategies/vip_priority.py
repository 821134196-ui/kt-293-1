from app.models.agent import Agent
from app.models.acd import QueueEntry
from app.strategies.base import RoutingStrategy


class VIPPriorityStrategy(RoutingStrategy):
    async def select(
        self,
        entries: list[QueueEntry],
        agents: list[Agent],
    ) -> tuple[QueueEntry | None, Agent | None]:
        if not entries or not agents:
            return None, None

        vip_entries = [e for e in entries if e.is_vip]
        normal_entries = [e for e in entries if not e.is_vip]

        if vip_entries:
            entry = sorted(vip_entries, key=lambda e: e.enqueued_at)[0]
            vip_agents = [a for a in agents if a.is_vip_handler]
            agent = vip_agents[0] if vip_agents else agents[0]
            return entry, agent

        entry = sorted(normal_entries, key=lambda e: (e.priority, e.enqueued_at))[0]
        agent = agents[0]
        return entry, agent
