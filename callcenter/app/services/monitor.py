from datetime import datetime, timedelta

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.monitor import MetricSnapshot, SLARecord
from app.models.acd import Queue, QueueEntry, EntryStatus
from app.models.agent import Agent, AgentState
from app.models.call import CallSession, CallState, CallRecord
from app.config import settings


class MonitorService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def collect_snapshot(self, queue_id: str | None = None) -> MetricSnapshot:
        now = datetime.utcnow()
        period_start = now - timedelta(minutes=5)

        waiting_q = select(func.count(QueueEntry.id)).where(
            QueueEntry.status == EntryStatus.WAITING
        )
        if queue_id:
            waiting_q = waiting_q.where(QueueEntry.queue_id == queue_id)

        active_q = select(func.count(CallSession.id)).where(
            CallSession.state.in_([CallState.CONNECTED, CallState.HOLD, CallState.CONFERENCE])
        )
        if queue_id:
            active_q = active_q.where(CallSession.queue_id == queue_id)

        avail_q = select(func.count(Agent.id)).where(
            Agent.state == AgentState.IDLE,
            Agent.current_call_count < Agent.max_concurrent_calls,
        )

        total_q = select(func.count(Agent.id))

        answered_q = select(func.count(CallRecord.id)).where(
            CallRecord.answered_at.isnot(None),
            CallRecord.started_at >= period_start,
        )
        if queue_id:
            answered_q = answered_q.where(CallRecord.queue_id == queue_id)

        abandoned_q = select(func.count(CallRecord.id)).where(
            CallRecord.answered_at.is_(None),
            CallRecord.ended_at.isnot(None),
            CallRecord.started_at >= period_start,
        )
        if queue_id:
            abandoned_q = abandoned_q.where(CallRecord.queue_id == queue_id)

        avg_wait_q = select(func.avg(CallRecord.wait_seconds)).where(
            CallRecord.started_at >= period_start,
            CallRecord.answered_at.isnot(None),
        )
        if queue_id:
            avg_wait_q = avg_wait_q.where(CallRecord.queue_id == queue_id)

        avg_talk_q = select(func.avg(CallRecord.duration_seconds)).where(
            CallRecord.started_at >= period_start,
            CallRecord.answered_at.isnot(None),
        )
        if queue_id:
            avg_talk_q = avg_talk_q.where(CallRecord.queue_id == queue_id)

        waiting = (await self.db.execute(waiting_q)).scalar() or 0
        active = (await self.db.execute(active_q)).scalar() or 0
        available = (await self.db.execute(avail_q)).scalar() or 0
        total_agents = (await self.db.execute(total_q)).scalar() or 0
        answered = (await self.db.execute(answered_q)).scalar() or 0
        abandoned = (await self.db.execute(abandoned_q)).scalar() or 0
        avg_wait = (await self.db.execute(avg_wait_q)).scalar() or 0.0
        avg_talk = (await self.db.execute(avg_talk_q)).scalar() or 0.0

        total = answered + abandoned
        answer_rate = (answered / total * 100) if total > 0 else 0.0
        abandon_rate = (abandoned / total * 100) if total > 0 else 0.0
        agent_utilization = ((total_agents - available) / total_agents * 100) if total_agents > 0 else 0.0

        sla_within = (await self.db.execute(
            select(func.count(CallRecord.id)).where(
                CallRecord.answered_at.isnot(None),
                CallRecord.wait_seconds <= settings.SLA_TARGET_SECONDS,
                CallRecord.started_at >= period_start,
            )
        )).scalar() or 0
        sla_pct = (sla_within / total * 100) if total > 0 else 0.0

        snapshot = MetricSnapshot(
            snapshot_time=now,
            queue_id=queue_id,
            waiting_calls=waiting,
            active_calls=active,
            available_agents=available,
            total_agents=total_agents,
            avg_wait_seconds=float(avg_wait),
            avg_talk_seconds=float(avg_talk),
            answered_calls=answered,
            abandoned_calls=abandoned,
            total_calls=total,
            answer_rate=answer_rate,
            abandon_rate=abandon_rate,
            agent_utilization=agent_utilization,
            sla_percentage=sla_pct,
        )
        self.db.add(snapshot)
        await self.db.flush()
        await self.db.refresh(snapshot)
        return snapshot

    async def get_dashboard(self) -> dict:
        queues_result = await self.db.execute(select(Queue).where(Queue.is_active == True))
        queues = queues_result.scalars().all()

        agents_result = await self.db.execute(select(Agent))
        agents = agents_result.scalars().all()

        total_waiting = 0
        total_active = 0
        total_available = 0
        queue_metrics = []

        for q in queues:
            waiting = (await self.db.execute(
                select(func.count(QueueEntry.id)).where(
                    QueueEntry.queue_id == q.id,
                    QueueEntry.status == EntryStatus.WAITING,
                )
            )).scalar() or 0

            active = (await self.db.execute(
                select(func.count(CallSession.id)).where(
                    CallSession.queue_id == q.id,
                    CallSession.state.in_([CallState.CONNECTED, CallState.HOLD]),
                )
            )).scalar() or 0

            avail = (await self.db.execute(
                select(func.count(Agent.id)).where(Agent.state == AgentState.IDLE)
            )).scalar() or 0

            total_waiting += waiting
            total_active += active
            total_available += avail

            queue_metrics.append({
                "queue_id": q.id,
                "queue_name": q.name,
                "waiting_calls": waiting,
                "active_calls": active,
                "available_agents": avail,
                "avg_wait_seconds": 0.0,
                "answer_rate": 0.0,
                "sla_percentage": 0.0,
            })

        total_agents = len(agents)
        on_call_agents = len([a for a in agents if a.state == AgentState.ON_CALL])
        utilization = (on_call_agents / total_agents * 100) if total_agents > 0 else 0.0

        return {
            "total_waiting": total_waiting,
            "total_active_calls": total_active,
            "total_available_agents": total_available,
            "total_agents": total_agents,
            "overall_answer_rate": 0.0,
            "overall_avg_wait": 0.0,
            "overall_avg_talk": 0.0,
            "overall_agent_utilization": utilization,
            "overall_sla": 0.0,
            "queues": queue_metrics,
        }

    async def compute_sla(self, queue_id: str, period_start: datetime, period_end: datetime) -> SLARecord:
        total = (await self.db.execute(
            select(func.count(CallRecord.id)).where(
                CallRecord.queue_id == queue_id,
                CallRecord.started_at >= period_start,
                CallRecord.started_at <= period_end,
            )
        )).scalar() or 0

        within = (await self.db.execute(
            select(func.count(CallRecord.id)).where(
                CallRecord.queue_id == queue_id,
                CallRecord.started_at >= period_start,
                CallRecord.started_at <= period_end,
                CallRecord.answered_at.isnot(None),
                CallRecord.wait_seconds <= settings.SLA_TARGET_SECONDS,
            )
        )).scalar() or 0

        actual_pct = (within / total * 100) if total > 0 else 0.0

        record = SLARecord(
            queue_id=queue_id,
            target_seconds=settings.SLA_TARGET_SECONDS,
            target_percent=settings.SLA_TARGET_PERCENT,
            actual_percent=actual_pct,
            period_start=period_start,
            period_end=period_end,
            calls_within_sla=within,
            calls_total=total,
        )
        self.db.add(record)
        await self.db.flush()
        await self.db.refresh(record)
        return record
