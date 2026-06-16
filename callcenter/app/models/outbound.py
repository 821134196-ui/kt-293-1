import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import String, Integer, Float, ForeignKey, Enum, DateTime, Boolean, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class CampaignType(str, PyEnum):
    PREDICTIVE = "predictive"
    PREVIEW = "preview"


class CampaignStatus(str, PyEnum):
    DRAFT = "draft"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TaskStatus(str, PyEnum):
    PENDING = "pending"
    DIALING = "dialing"
    CONNECTED = "connected"
    FAILED = "failed"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    DNC_BLOCKED = "dnc_blocked"
    FREQUENCY_EXCEEDED = "frequency_exceeded"


class OutboundCampaign(Base):
    __tablename__ = "outbound_campaigns"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    campaign_type: Mapped[CampaignType] = mapped_column(Enum(CampaignType), nullable=False)
    status: Mapped[CampaignStatus] = mapped_column(Enum(CampaignStatus), default=CampaignStatus.DRAFT)
    skill_group_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("skill_groups.id"), nullable=True)
    queue_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("queues.id"), nullable=True)
    caller_id: Mapped[str] = mapped_column(String(64), nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    retry_interval_seconds: Mapped[int] = mapped_column(Integer, default=300)
    pacing_rate: Mapped[float] = mapped_column(Float, default=1.0)
    dnc_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    max_calls_per_day: Mapped[int] = mapped_column(Integer, default=3)
    start_time: Mapped[str] = mapped_column(String(8), default="09:00")
    end_time: Mapped[str] = mapped_column(String(8), default="20:00")
    ivr_flow_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    script_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tasks: Mapped[list["OutboundTask"]] = relationship(back_populates="campaign")


class OutboundTask(Base):
    __tablename__ = "outbound_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    campaign_id: Mapped[str] = mapped_column(String(36), ForeignKey("outbound_campaigns.id"), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(32), nullable=False)
    contact_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[TaskStatus] = mapped_column(Enum(TaskStatus), default=TaskStatus.PENDING)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    assigned_agent_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    call_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    result_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    result_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    campaign: Mapped["OutboundCampaign"] = relationship(back_populates="tasks")
