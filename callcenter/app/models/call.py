import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import String, Integer, Float, ForeignKey, Enum, DateTime, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class CallState(str, PyEnum):
    RINGING = "ringing"
    CONNECTED = "connected"
    HOLD = "hold"
    TRANSFER = "transfer"
    CONFERENCE = "conference"
    ENDED = "ended"


class CallDirection(str, PyEnum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class CallSession(Base):
    __tablename__ = "call_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    call_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    direction: Mapped[CallDirection] = mapped_column(Enum(CallDirection), nullable=False)
    state: Mapped[CallState] = mapped_column(Enum(CallState), default=CallState.RINGING)
    caller_id: Mapped[str] = mapped_column(String(64), nullable=False)
    callee_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    agent_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("agents.id"), nullable=True)
    queue_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    skill_group_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    is_vip: Mapped[bool] = mapped_column(default=False)
    ivr_flow_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    ring_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    hold_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    transfer_from_agent_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    transfer_to_agent_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    conference_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class CallRecord(Base):
    __tablename__ = "call_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    call_id: Mapped[str] = mapped_column(String(64), ForeignKey("call_sessions.call_id"), nullable=False)
    agent_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    direction: Mapped[CallDirection] = mapped_column(Enum(CallDirection), nullable=False)
    caller_id: Mapped[str] = mapped_column(String(64), nullable=False)
    callee_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    queue_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    wait_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    hold_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    recording_path: Mapped[str | None] = mapped_column(String(256), nullable=True)
    recording_duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    recording_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    disposition: Mapped[str | None] = mapped_column(String(32), nullable=True)
    hangup_cause: Mapped[str | None] = mapped_column(String(32), nullable=True)
    tags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
