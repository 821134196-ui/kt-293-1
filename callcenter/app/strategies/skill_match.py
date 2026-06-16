from app.models.agent import Agent
from app.models.acd import QueueEntry
from app.strategies.base import RoutingStrategy


class SkillMatchStrategy(RoutingStrategy):
    async def select(
        self,
        entries: list[QueueEntry],
        agents: list[Agent],
    ) -> tuple[QueueEntry | None, Agent | None]:
        if not entries or not agents:
            return None, None

        for entry in sorted(entries, key=lambda e: (e.priority, e.enqueued_at)):
            required_skill = entry.skill_group_id
            if not required_skill:
                return entry, agents[0]

            best_agent = None
            best_level = -1
            for agent in agents:
                for skill in agent.skills:
                    if skill.skill_group_id == required_skill and skill.level > best_level:
                        best_agent = agent
                        best_level = skill.level

            if best_agent:
                return entry, best_agent

        return entries[0], agents[0]
