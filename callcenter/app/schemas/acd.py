from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class OverflowTypeEnum(str, Enum):
    TO_QUEUE = "to_queue"
    TO_VOICEMAIL = "to_voicemail"
    TO_NUMBER = "to_number"


class EntryStatusEnum(str, Enum):
    WAITING = "waiting"
    ROUTING = "routing"
    ANSWERED = "answered"
    ABANDONED = "abandoned"
    OVERFLOWED = "overflowed"
    VOICEMAIL = "voicemail"


class QueueCreate(BaseModel):
    name: str
    skill_group_id: str | None = None
    strategy: str = "longest_wait"
    max_queue_size: int = 100
    timeout_seconds: int = 120
    vip_priority_enabled: bool = True
    priority: int = 0


class QueueRead(BaseModel):
    id: str
    name: str
    skill_group_id: str | None
    strategy: str
    max_queue_size: int
    timeout_seconds: int
    vip_priority_enabled: bool
    priority: int
    is_active: bool

    class Config:
        from_attributes = True


class QueueOverflowCreate(BaseModel):
    overflow_type: OverflowTypeEnum
    target_queue_id: str | None = None
    target_number: str | None = None
    timeout_threshold: int = 120
    priority: int = 0


class QueueOverflowRead(BaseModel):
    id: str
    queue_id: str
    overflow_type: OverflowTypeEnum
    target_queue_id: str | None
    target_number: str | None
    timeout_threshold: int
    priority: int

    class Config:
        from_attributes = True


class EnqueueRequest(BaseModel):
    queue_id: str
    call_id: str
    caller_id: str
    is_vip: bool = False
    skill_group_id: str | None = None
    priority: int = 0


class QueueEntryRead(BaseModel):
    id: str
    queue_id: str
    call_id: str
    caller_id: str
    is_vip: bool
    skill_group_id: str | None
    priority: int
    status: EntryStatusEnum
    enqueued_at: datetime
    dequeued_at: datetime | None
    assigned_agent_id: str | None
    wait_seconds: float

    class Config:
        from_attributes = True


class DequeueResult(BaseModel):
    entry_id: str
    call_id: str
    caller_id: str
    assigned_agent_id: str
    queue_id: str
    wait_seconds: float


class OverflowResult(BaseModel):
    entry_id: str
    overflow_type: OverflowTypeEnum
    target: str | None
