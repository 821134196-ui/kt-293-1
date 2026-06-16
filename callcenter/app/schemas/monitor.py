from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class MetricSnapshotRead(BaseModel):
    id: str
    snapshot_time: datetime
    queue_id: str | None
    skill_group_id: str | None
    waiting_calls: int
    active_calls: int
    available_agents: int
    total_agents: int
    avg_wait_seconds: float
    avg_talk_seconds: float
    answered_calls: int
    abandoned_calls: int
    total_calls: int
    answer_rate: float
    abandon_rate: float
    agent_utilization: float
    sla_percentage: float
    metrics_json: dict | None

    class Config:
        from_attributes = True


class SLARecordRead(BaseModel):
    id: str
    queue_id: str
    target_seconds: int
    target_percent: float
    actual_percent: float
    period_start: datetime
    period_end: datetime
    calls_within_sla: int
    calls_total: int

    class Config:
        from_attributes = True


class QueueMetrics(BaseModel):
    queue_id: str
    queue_name: str | None = None
    waiting_calls: int
    active_calls: int
    available_agents: int
    avg_wait_seconds: float
    answer_rate: float
    sla_percentage: float


class AgentMetrics(BaseModel):
    agent_id: str
    agent_name: str
    state: str
    current_call_count: int
    total_calls_handled: int
    total_talk_seconds: float
    total_idle_seconds: float
    utilization: float


class DashboardMetrics(BaseModel):
    total_waiting: int
    total_active_calls: int
    total_available_agents: int
    total_agents: int
    overall_answer_rate: float
    overall_avg_wait: float
    overall_avg_talk: float
    overall_agent_utilization: float
    overall_sla: float
    queues: list[QueueMetrics]
