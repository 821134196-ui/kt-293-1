import uuid
from enum import Enum as PyEnum

from sqlalchemy import String, Text, ForeignKey, Enum, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class NodeType(str, PyEnum):
    ANNOUNCEMENT = "announcement"
    MENU = "menu"
    TRANSFER_AGENT = "transfer_agent"
    TRANSFER_QUEUE = "transfer_queue"
    VOICEMAIL = "voicemail"
    HANGUP = "hangup"


class IVRFlow(Base):
    __tablename__ = "ivr_flows"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    root_node_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("ivr_nodes.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    version: Mapped[int] = mapped_column(default=1)

    nodes: Mapped[list["IVRNode"]] = relationship(back_populates="flow", foreign_keys="IVRNode.flow_id")


class IVRNode(Base):
    __tablename__ = "ivr_nodes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    flow_id: Mapped[str] = mapped_column(String(36), ForeignKey("ivr_flows.id"), nullable=False)
    parent_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("ivr_nodes.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    node_type: Mapped[NodeType] = mapped_column(Enum(NodeType), nullable=False)
    dtmf_key: Mapped[str | None] = mapped_column(String(10), nullable=True)
    announcement_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    tts_voice: Mapped[str | None] = mapped_column(String(64), nullable=True)
    transfer_target: Mapped[str | None] = mapped_column(String(128), nullable=True)
    queue_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    max_retries: Mapped[int] = mapped_column(default=3)
    timeout_seconds: Mapped[int] = mapped_column(default=5)
    next_node_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("ivr_nodes.id"), nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    flow: Mapped["IVRFlow"] = relationship(back_populates="nodes", foreign_keys=[flow_id])
    children: Mapped[list["IVRNode"]] = relationship(back_populates="parent", foreign_keys=[parent_id])
    parent: Mapped["IVRNode | None"] = relationship(remote_side="IVRNode.id", foreign_keys=[parent_id])
