from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class NodeTypeEnum(str, Enum):
    ANNOUNCEMENT = "announcement"
    MENU = "menu"
    TRANSFER_AGENT = "transfer_agent"
    TRANSFER_QUEUE = "transfer_queue"
    VOICEMAIL = "voicemail"
    HANGUP = "hangup"


class IVRNodeCreate(BaseModel):
    parent_id: str | None = None
    name: str
    node_type: NodeTypeEnum
    dtmf_key: str | None = None
    announcement_text: str | None = None
    tts_voice: str | None = None
    transfer_target: str | None = None
    queue_id: str | None = None
    max_retries: int = 3
    timeout_seconds: int = 5
    next_node_id: str | None = None
    metadata_json: dict | None = None


class IVRNodeRead(IVRNodeCreate):
    id: str
    flow_id: str

    class Config:
        from_attributes = True


class IVRFlowCreate(BaseModel):
    name: str
    description: str | None = None


class IVRFlowRead(BaseModel):
    id: str
    name: str
    description: str | None
    root_node_id: str | None
    is_active: bool
    version: int

    class Config:
        from_attributes = True


class IVRFlowUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    is_active: bool | None = None
    root_node_id: str | None = None


class DTMFInput(BaseModel):
    call_id: str
    flow_id: str
    current_node_id: str
    dtmf: str = Field(..., max_length=10)


class IVRStepResult(BaseModel):
    call_id: str
    current_node_id: str
    next_node_id: str | None
    node_type: NodeTypeEnum
    announcement_text: str | None
    action: str | None = None
    action_target: str | None = None
