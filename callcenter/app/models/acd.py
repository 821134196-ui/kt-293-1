import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import String, Integer, Float, ForeignKey, Enum, DateTime, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class EntryStatus(str, PyEnum):
    WAITING = "waiting"
    ROUTING = "routing"
    ANSWERED = "answered"
    ABANDONED = "abandoned"
    OVERFLOWED = "overflowed"
    VOICEMAIL = "voicemail"


class OverflowType(str, PyEnum):
    TO_QUEUE = "to_queue"
    TO_VOICEMAIL = "to_voicemail"
    TO_NUMBER = "to_number"


class Queue(Base):
    __tablename__ = "queues"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    skill_group_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("skill_groups.id"), nullable=True)
    strategy: Mapped[str] = mapped_column(String(32), default="longest_wait")
    max_queue_size: Mapped[int] = mapped_column(Integer, default=100)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=120)
    vip_priority_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    entries: Mapped[list["QueueEntry"]] = relationship(back_populates="queue")
    overflows: Mapped[list["QueueOverflow"]] = relationship(back_populates="queue", foreign_keys="QueueOverflow.queue_id")


class QueueOverflow(Base):
    __tablename__ = "queue_overflows"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    queue_id: Mapped[str] = mapped_column(String(36), ForeignKey("queues.id"), nullable=False)
    overflow_type: Mapped[OverflowType] = mapped_column(Enum(OverflowType), nullable=False)
    target_queue_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("queues.id"), nullable=True)
    target_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    timeout_threshold: Mapped[int] = mapped_column(Integer, default=120)
    priority: Mapped[int] = mapped_column(Integer, default=0)

    queue: Mapped["Queue"] = relationship(back_populates="overflows", foreign_keys=[queue_id])


class QueueEntry(Base):
    __tablename__ = "queue_entries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    queue_id: Mapped[str] = mapped_column(String(36), ForeignKey("queues.id"), nullable=False)
    call_id: Mapped[str] = mapped_column(String(36), nullable=False)
    caller_id: Mapped[str] = mapped_column(String(64), nullable=False)
    is_vip: Mapped[bool] = mapped_column(Boolean, default=False)
    skill_group_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[EntryStatus] = mapped_column(Enum(EntryStatus), default=EntryStatus.WAITING)
    enqueued_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    dequeued_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    assigned_agent_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    wait_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    abandon_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    queue: Mapped["Queue"] = relationship(back_populates="entries")
