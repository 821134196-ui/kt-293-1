import uuid
from datetime import datetime

from sqlalchemy import String, Integer, Float, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class MetricSnapshot(Base):
    __tablename__ = "metric_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    snapshot_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    queue_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    skill_group_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    waiting_calls: Mapped[int] = mapped_column(Integer, default=0)
    active_calls: Mapped[int] = mapped_column(Integer, default=0)
    available_agents: Mapped[int] = mapped_column(Integer, default=0)
    total_agents: Mapped[int] = mapped_column(Integer, default=0)
    avg_wait_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    avg_talk_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    answered_calls: Mapped[int] = mapped_column(Integer, default=0)
    abandoned_calls: Mapped[int] = mapped_column(Integer, default=0)
    total_calls: Mapped[int] = mapped_column(Integer, default=0)
    answer_rate: Mapped[float] = mapped_column(Float, default=0.0)
    abandon_rate: Mapped[float] = mapped_column(Float, default=0.0)
    agent_utilization: Mapped[float] = mapped_column(Float, default=0.0)
    sla_percentage: Mapped[float] = mapped_column(Float, default=0.0)
    metrics_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class SLARecord(Base):
    __tablename__ = "sla_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    queue_id: Mapped[str] = mapped_column(String(36), nullable=False)
    target_seconds: Mapped[int] = mapped_column(Integer, default=20)
    target_percent: Mapped[float] = mapped_column(Float, default=80.0)
    actual_percent: Mapped[float] = mapped_column(Float, default=0.0)
    period_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    calls_within_sla: Mapped[int] = mapped_column(Integer, default=0)
    calls_total: Mapped[int] = mapped_column(Integer, default=0)
