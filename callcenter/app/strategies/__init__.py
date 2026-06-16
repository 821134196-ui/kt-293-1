from app.strategies.base import RoutingStrategy
from app.strategies.longest_wait import LongestWaitStrategy
from app.strategies.most_idle import MostIdleStrategy
from app.strategies.skill_match import SkillMatchStrategy
from app.strategies.vip_priority import VIPPriorityStrategy

STRATEGY_REGISTRY: dict[str, type[RoutingStrategy]] = {
    "longest_wait": LongestWaitStrategy,
    "most_idle": MostIdleStrategy,
    "skill_match": SkillMatchStrategy,
    "vip_priority": VIPPriorityStrategy,
}


def get_strategy(name: str) -> RoutingStrategy:
    cls = STRATEGY_REGISTRY.get(name)
    if cls is None:
        raise ValueError(f"Unknown routing strategy: {name}")
    return cls()
