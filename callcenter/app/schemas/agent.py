from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class AgentStateEnum(str, Enum):
    IDLE = "idle"
    BUSY = "busy"
    ON_CALL = "on_call"
    BREAK = "break"
    AFTER_CALL_WORK = "after_call_work"
    OFFLINE = "offline"


class SkillGroupCreate(BaseModel):
    name: str
    description: str | None = None


class SkillGroupRead(BaseModel):
    id: str
    name: str
    description: str | None

    class Config:
        from_attributes = True


class AgentSkillCreate(BaseModel):
    skill_group_id: str
    level: int = 1


class AgentSkillRead(BaseModel):
    id: str
    agent_id: str
    skill_group_id: str
    level: int

    class Config:
        from_attributes = True


class AgentCreate(BaseModel):
    extension: str
    name: str
    is_vip_handler: bool = False
    max_concurrent_calls: int = 1


class AgentRead(BaseModel):
    id: str
    extension: str
    name: str
    state: AgentStateEnum
    state_changed_at: datetime
    is_vip_handler: bool
    max_concurrent_calls: int
    current_call_count: int
    total_idle_seconds: float
    total_talk_seconds: float
    total_calls_handled: int

    class Config:
        from_attributes = True


class AgentStateChange(BaseModel):
    target_state: AgentStateEnum


class AgentStateRead(BaseModel):
    agent_id: str
    previous_state: AgentStateEnum
    current_state: AgentStateEnum
    changed_at: datetime
