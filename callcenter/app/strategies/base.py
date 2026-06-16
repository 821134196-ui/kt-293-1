from abc import ABC, abstractmethod

from app.models.agent import Agent
from app.models.acd import QueueEntry


class RoutingStrategy(ABC):
    @abstractmethod
    async def select(
        self,
        entries: list[QueueEntry],
        agents: list[Agent],
    ) -> tuple[QueueEntry | None, Agent | None]:
        ...
