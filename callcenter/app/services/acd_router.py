from datetime import datetime

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.acd import Queue, QueueEntry, QueueOverflow, EntryStatus, OverflowType
from app.models.agent import Agent, AgentState
from app.schemas.acd import DequeueResult, OverflowResult, OverflowTypeEnum
from app.strategies import get_strategy
from app.config import settings


class ACDRouterService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def enqueue(self, data) -> QueueEntry:
        queue = await self.db.get(Queue, data.queue_id)
        if not queue:
            raise ValueError(f"Queue {data.queue_id} not found")

        waiting_count = await self._count_waiting(data.queue_id)
        if waiting_count >= queue.max_queue_size:
            overflow_result = await self._handle_overflow(queue, None)
            if overflow_result:
                raise ValueError(f"Queue full, overflowed to {overflow_result.target}")

        entry = QueueEntry(
            queue_id=data.queue_id,
            call_id=data.call_id,
            caller_id=data.caller_id,
            is_vip=data.is_vip,
            skill_group_id=data.skill_group_id or queue.skill_group_id,
            priority=data.priority,
        )
        self.db.add(entry)
        await self.db.flush()
        await self.db.refresh(entry)
        return entry

    async def dequeue(self, queue_id: str) -> DequeueResult | None:
        queue = await self.db.get(Queue, queue_id)
        if not queue:
            return None

        waiting_entries = await self._get_waiting_entries(queue_id)
        available_agents = await self._get_available_agents(queue.skill_group_id)

        if not waiting_entries or not available_agents:
            return None

        strategy = get_strategy(queue.strategy)
        entry, agent = await strategy.select(waiting_entries, available_agents)
        if not entry or not agent:
            return None

        now = datetime.utcnow()
        entry.status = EntryStatus.ROUTING
        entry.dequeued_at = now
        entry.assigned_agent_id = agent.id
        entry.wait_seconds = (now - entry.enqueued_at).total_seconds()
        agent.state = AgentState.ON_CALL
        agent.state_changed_at = now
        agent.current_call_count += 1
        agent.total_calls_handled += 1

        await self.db.flush()

        return DequeueResult(
            entry_id=entry.id,
            call_id=entry.call_id,
            caller_id=entry.caller_id,
            assigned_agent_id=agent.id,
            queue_id=queue_id,
            wait_seconds=entry.wait_seconds,
        )

    async def check_timeouts(self) -> list[OverflowResult]:
        result = await self.db.execute(select(Queue).where(Queue.is_active == True))
        queues = result.scalars().all()
        overflow_results = []

        for queue in queues:
            entries = await self._get_waiting_entries(queue.id)
            now = datetime.utcnow()
            for entry in entries:
                wait = (now - entry.enqueued_at).total_seconds()
                if wait >= queue.timeout_seconds:
                    overflow = await self._handle_overflow(queue, entry)
                    if overflow:
                        overflow_results.append(overflow)
                    else:
                        entry.status = EntryStatus.ABANDONED
                        entry.dequeued_at = now
                        entry.wait_seconds = wait
                        entry.abandon_reason = "timeout"
                        await self.db.flush()

        return overflow_results

    async def _handle_overflow(self, queue: Queue, entry: QueueEntry | None) -> OverflowResult | None:
        overflows = sorted(queue.overflows, key=lambda o: o.priority)
        for overflow in overflows:
            if overflow.overflow_type == OverflowType.TO_QUEUE:
                if entry:
                    entry.status = EntryStatus.OVERFLOWED
                    entry.dequeued_at = datetime.utcnow()
                    entry.abandon_reason = f"overflow_to_queue_{overflow.target_queue_id}"
                    await self.db.flush()
                return OverflowResult(
                    entry_id=entry.id if entry else "",
                    overflow_type=OverflowTypeEnum(overflow.overflow_type.value),
                    target=overflow.target_queue_id,
                )
            elif overflow.overflow_type == OverflowType.TO_VOICEMAIL:
                if entry:
                    entry.status = EntryStatus.VOICEMAIL
                    entry.dequeued_at = datetime.utcnow()
                    entry.abandon_reason = "overflow_to_voicemail"
                    await self.db.flush()
                return OverflowResult(
                    entry_id=entry.id if entry else "",
                    overflow_type=OverflowTypeEnum(overflow.overflow_type.value),
                    target=overflow.target_number,
                )
            elif overflow.overflow_type == OverflowType.TO_NUMBER:
                if entry:
                    entry.status = EntryStatus.OVERFLOWED
                    entry.dequeued_at = datetime.utcnow()
                    entry.abandon_reason = f"overflow_to_number_{overflow.target_number}"
                    await self.db.flush()
                return OverflowResult(
                    entry_id=entry.id if entry else "",
                    overflow_type=OverflowTypeEnum(overflow.overflow_type.value),
                    target=overflow.target_number,
                )
        return None

    async def _count_waiting(self, queue_id: str) -> int:
        result = await self.db.execute(
            select(QueueEntry).where(
                QueueEntry.queue_id == queue_id,
                QueueEntry.status == EntryStatus.WAITING,
            )
        )
        return len(result.scalars().all())

    async def _get_waiting_entries(self, queue_id: str) -> list[QueueEntry]:
        result = await self.db.execute(
            select(QueueEntry).where(
                QueueEntry.queue_id == queue_id,
                QueueEntry.status == EntryStatus.WAITING,
            )
        )
        return list(result.scalars().all())

    async def _get_available_agents(self, skill_group_id: str | None) -> list[Agent]:
        query = select(Agent).where(
            Agent.state == AgentState.IDLE,
            Agent.current_call_count < Agent.max_concurrent_calls,
        )
        if skill_group_id:
            from app.models.agent import AgentSkill
            query = query.join(AgentSkill).where(AgentSkill.skill_group_id == skill_group_id)
        result = await self.db.execute(query)
        return list(result.scalars().all())
