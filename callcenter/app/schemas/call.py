from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class CallStateEnum(str, Enum):
    RINGING = "ringing"
    CONNECTED = "connected"
    HOLD = "hold"
    TRANSFER = "transfer"
    CONFERENCE = "conference"
    ENDED = "ended"


class CallDirectionEnum(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class CallSessionCreate(BaseModel):
    call_id: str
    direction: CallDirectionEnum
    caller_id: str
    callee_id: str | None = None
    agent_id: str | None = None
    queue_id: str | None = None
    skill_group_id: str | None = None
    is_vip: bool = False
    ivr_flow_id: str | None = None
    metadata_json: dict | None = None


class CallSessionRead(BaseModel):
    id: str
    call_id: str
    direction: CallDirectionEnum
    state: CallStateEnum
    caller_id: str
    callee_id: str | None
    agent_id: str | None
    queue_id: str | None
    skill_group_id: str | None
    is_vip: bool
    ivr_flow_id: str | None
    created_at: datetime
    answered_at: datetime | None
    ended_at: datetime | None
    duration_seconds: float
    ring_seconds: float
    hold_seconds: float
    transfer_from_agent_id: str | None
    transfer_to_agent_id: str | None

    class Config:
        from_attributes = True


class CallActionRequest(BaseModel):
    action: str
    target_agent_id: str | None = None
    target_number: str | None = None
    reason: str | None = None


class CallActionResponse(BaseModel):
    call_id: str
    previous_state: CallStateEnum
    current_state: CallStateEnum
    action: str
    timestamp: datetime


class CallRecordRead(BaseModel):
    id: str
    call_id: str
    agent_id: str | None
    direction: CallDirectionEnum
    caller_id: str
    callee_id: str | None
    queue_id: str | None
    started_at: datetime
    answered_at: datetime | None
    ended_at: datetime | None
    duration_seconds: float
    wait_seconds: float
    hold_seconds: float
    recording_path: str | None
    recording_duration: float | None
    recording_status: str | None
    disposition: str | None
    hangup_cause: str | None

    class Config:
        from_attributes = True


class CallRecordUpdate(BaseModel):
    disposition: str | None = None
    hangup_cause: str | None = None
    notes: str | None = None
    tags: list[str] | None = None
