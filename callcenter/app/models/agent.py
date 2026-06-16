import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import String, Integer, Float, ForeignKey, Enum, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class AgentState(str, PyEnum):
    IDLE = "idle"
    BUSY = "busy"
    ON_CALL = "on_call"
    BREAK = "break"
    AFTER_CALL_WORK = "after_call_work"
    OFFLINE = "offline"


VALID_TRANSITIONS: dict[AgentState, set[AgentState]] = {
    AgentState.IDLE: {AgentState.BUSY, AgentState.ON_CALL, AgentState.BREAK, AgentState.OFFLINE},
    AgentState.BUSY: {AgentState.IDLE, AgentState.ON_CALL, AgentState.BREAK, AgentState.OFFLINE},
    AgentState.ON_CALL: {AgentState.AFTER_CALL_WORK, AgentState.IDLE},
    AgentState.BREAK: {AgentState.IDLE, AgentState.OFFLINE},
    AgentState.AFTER_CALL_WORK: {AgentState.IDLE, AgentState.BREAK, AgentState.OFFLINE},
    AgentState.OFFLINE: {AgentState.IDLE},
}


class SkillGroup(Base):
    __tablename__ = "skill_groups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(256), nullable=True)

    agents: Mapped[list["AgentSkill"]] = relationship(back_populates="skill_group")


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    extension: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    state: Mapped[AgentState] = mapped_column(Enum(AgentState), default=AgentState.OFFLINE)
    state_changed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    is_vip_handler: Mapped[bool] = mapped_column(Boolean, default=False)
    max_concurrent_calls: Mapped[int] = mapped_column(Integer, default=1)
    current_call_count: Mapped[int] = mapped_column(Integer, default=0)
    total_idle_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    total_talk_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    total_calls_handled: Mapped[int] = mapped_column(Integer, default=0)

    skills: Mapped[list["AgentSkill"]] = relationship(back_populates="agent")


class AgentSkill(Base):
    __tablename__ = "agent_skills"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), nullable=False)
    skill_group_id: Mapped[str] = mapped_column(String(36), ForeignKey("skill_groups.id"), nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1)

    agent: Mapped["Agent"] = relationship(back_populates="skills")
    skill_group: Mapped["SkillGroup"] = relationship(back_populates="agents")
