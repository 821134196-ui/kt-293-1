from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent import Agent, AgentState, VALID_TRANSITIONS
from app.services.monitor import MonitorService


class AgentStateService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.monitor = MonitorService(db)

    async def transition(self, agent: Agent, target: AgentState) -> Agent:
        current = AgentState(agent.state.value)
        allowed = VALID_TRANSITIONS.get(current, set())
        if target not in allowed:
            raise ValueError(f"Invalid transition: {current.value} -> {target.value}")

        now = datetime.utcnow()
        elapsed = (now - agent.state_changed_at).total_seconds()

        if current == AgentState.IDLE:
            agent.total_idle_seconds += elapsed
        elif current == AgentState.ON_CALL:
            agent.total_talk_seconds += elapsed

        if target == AgentState.ON_CALL:
            agent.current_call_count += 1
            agent.total_calls_handled += 1
        elif current == AgentState.ON_CALL and target != AgentState.ON_CALL:
            agent.current_call_count = max(0, agent.current_call_count - 1)

        agent.state = target
        agent.state_changed_at = now
        await self.db.flush()
        return agent

    async def get_available_agents(self, skill_group_id: str | None = None) -> list[Agent]:
        query = select(Agent).where(
            Agent.state == AgentState.IDLE,
            Agent.current_call_count < Agent.max_concurrent_calls,
        )
        if skill_group_id:
            query = query.join(Agent.skills).where(Agent.skill_group_id == skill_group_id)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_idle_duration(self, agent: Agent) -> float:
        if agent.state == AgentState.IDLE:
            return (datetime.utcnow() - agent.state_changed_at).total_seconds()
        return 0.0
