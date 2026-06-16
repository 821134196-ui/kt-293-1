from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.call import CallSession, CallRecord, CallState, CallDirection
from app.models.agent import Agent, AgentState
from app.schemas.call import CallActionResponse, CallStateEnum
from app.config import settings


CALL_STATE_TRANSITIONS: dict[CallState, set[CallState]] = {
    CallState.RINGING: {CallState.CONNECTED, CallState.ENDED},
    CallState.CONNECTED: {CallState.HOLD, CallState.TRANSFER, CallState.CONFERENCE, CallState.ENDED},
    CallState.HOLD: {CallState.CONNECTED, CallState.ENDED},
    CallState.TRANSFER: {CallState.CONNECTED, CallState.ENDED},
    CallState.CONFERENCE: {CallState.CONNECTED, CallState.ENDED},
    CallState.ENDED: set(),
}


class CallSessionService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data) -> CallSession:
        session = CallSession(**data.model_dump())
        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)
        return session

    async def get_by_call_id(self, call_id: str) -> CallSession | None:
        result = await self.db.execute(
            select(CallSession).where(CallSession.call_id == call_id)
        )
        return result.scalar_one_or_none()

    async def action(self, call_id: str, action: str, target_agent_id: str | None = None, target_number: str | None = None, reason: str | None = None) -> CallActionResponse:
        session = await self.get_by_call_id(call_id)
        if not session:
            raise ValueError(f"Call session {call_id} not found")

        previous = CallState(session.state.value)

        if action == "answer":
            session.state = CallState.CONNECTED
            session.answered_at = datetime.utcnow()
            if session.ring_seconds == 0 and session.created_at:
                session.ring_seconds = (session.answered_at - session.created_at).total_seconds()
        elif action == "hold":
            session.state = CallState.HOLD
        elif action == "unhold":
            session.state = CallState.CONNECTED
        elif action == "transfer":
            session.state = CallState.TRANSFER
            session.transfer_from_agent_id = session.agent_id
            session.transfer_to_agent_id = target_agent_id
        elif action == "conference":
            session.state = CallState.CONFERENCE
        elif action == "hangup":
            session.state = CallState.ENDED
            session.ended_at = datetime.utcnow()
            if session.answered_at:
                session.duration_seconds = (session.ended_at - session.answered_at).total_seconds()
            await self._release_agent(session)
            await self._create_record(session, reason)
        else:
            raise ValueError(f"Unknown action: {action}")

        allowed = CALL_STATE_TRANSITIONS.get(previous, set())
        if session.state not in allowed and action != "hangup":
            raise ValueError(f"Invalid transition: {previous.value} -> {session.state.value}")

        await self.db.flush()

        return CallActionResponse(
            call_id=call_id,
            previous_state=CallStateEnum(previous.value),
            current_state=CallStateEnum(session.state.value),
            action=action,
            timestamp=datetime.utcnow(),
        )

    async def _release_agent(self, session: CallSession):
        if session.agent_id:
            agent = await self.db.get(Agent, session.agent_id)
            if agent:
                agent.state = AgentState.AFTER_CALL_WORK
                agent.state_changed_at = datetime.utcnow()
                agent.current_call_count = max(0, agent.current_call_count - 1)

    async def _create_record(self, session: CallSession, hangup_cause: str | None = None):
        record = CallRecord(
            call_id=session.call_id,
            agent_id=session.agent_id,
            direction=CallDirection(session.direction.value),
            caller_id=session.caller_id,
            callee_id=session.callee_id,
            queue_id=session.queue_id,
            started_at=session.created_at,
            answered_at=session.answered_at,
            ended_at=session.ended_at,
            duration_seconds=session.duration_seconds,
            wait_seconds=session.ring_seconds,
            hold_seconds=session.hold_seconds,
            recording_status="placeholder",
            hangup_cause=hangup_cause or "normal",
        )
        self.db.add(record)
        await self.db.flush()
