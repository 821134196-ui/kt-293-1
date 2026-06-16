from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class CampaignTypeEnum(str, Enum):
    PREDICTIVE = "predictive"
    PREVIEW = "preview"


class CampaignStatusEnum(str, Enum):
    DRAFT = "draft"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TaskStatusEnum(str, Enum):
    PENDING = "pending"
    DIALING = "dialing"
    CONNECTED = "connected"
    FAILED = "failed"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    DNC_BLOCKED = "dnc_blocked"
    FREQUENCY_EXCEEDED = "frequency_exceeded"


class CampaignCreate(BaseModel):
    name: str
    campaign_type: CampaignTypeEnum
    skill_group_id: str | None = None
    queue_id: str | None = None
    caller_id: str
    max_attempts: int = 3
    retry_interval_seconds: int = 300
    pacing_rate: float = 1.0
    dnc_enabled: bool = True
    max_calls_per_day: int = 3
    start_time: str = "09:00"
    end_time: str = "20:00"
    ivr_flow_id: str | None = None
    script_text: str | None = None


class CampaignRead(BaseModel):
    id: str
    name: str
    campaign_type: CampaignTypeEnum
    status: CampaignStatusEnum
    skill_group_id: str | None
    queue_id: str | None
    caller_id: str
    max_attempts: int
    retry_interval_seconds: int
    pacing_rate: float
    dnc_enabled: bool
    max_calls_per_day: int
    start_time: str
    end_time: str
    ivr_flow_id: str | None
    script_text: str | None
    created_at: datetime
    started_at: datetime | None
    ended_at: datetime | None

    class Config:
        from_attributes = True


class CampaignStatusUpdate(BaseModel):
    status: CampaignStatusEnum


class OutboundTaskCreate(BaseModel):
    phone_number: str
    contact_name: str | None = None
    metadata_json: dict | None = None


class OutboundTaskBulkCreate(BaseModel):
    tasks: list[OutboundTaskCreate]


class OutboundTaskRead(BaseModel):
    id: str
    campaign_id: str
    phone_number: str
    contact_name: str | None
    status: TaskStatusEnum
    attempt_count: int
    last_attempt_at: datetime | None
    assigned_agent_id: str | None
    call_id: str | None
    result_code: str | None
    result_notes: str | None
    created_at: datetime
    completed_at: datetime | None

    class Config:
        from_attributes = True


class OutboundTaskUpdate(BaseModel):
    result_code: str | None = None
    result_notes: str | None = None


class PreviewDialResult(BaseModel):
    task_id: str
    phone_number: str
    contact_name: str | None
    script_text: str | None
    campaign_name: str
