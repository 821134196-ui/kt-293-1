from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ivr import IVRNode, IVRFlow, NodeType
from app.schemas.ivr import DTMFInput, IVRStepResult, NodeTypeEnum


class IVREngine:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def step(self, data: DTMFInput) -> IVRStepResult:
        current = await self.db.get(IVRNode, data.current_node_id)
        if not current:
            return IVRStepResult(
                call_id=data.call_id,
                current_node_id=data.current_node_id,
                next_node_id=None,
                node_type=NodeTypeEnum.HANGUP,
                announcement_text="节点不存在，通话结束。",
                action="hangup",
                action_target=None,
            )

        if current.node_type == NodeType.ANNOUNCEMENT:
            return IVRStepResult(
                call_id=data.call_id,
                current_node_id=current.id,
                next_node_id=current.next_node_id,
                node_type=NodeTypeEnum.ANNOUNCEMENT,
                announcement_text=current.announcement_text,
                action=None,
                action_target=None,
            )

        if current.node_type == NodeType.MENU:
            next_node = await self._resolve_menu(current, data.dtmf)
            if next_node:
                return IVRStepResult(
                    call_id=data.call_id,
                    current_node_id=current.id,
                    next_node_id=next_node.id,
                    node_type=NodeTypeEnum(next_node.node_type.value),
                    announcement_text=next_node.announcement_text,
                    action=None,
                    action_target=None,
                )
            return IVRStepResult(
                call_id=data.call_id,
                current_node_id=current.id,
                next_node_id=current.id,
                node_type=NodeTypeEnum.MENU,
                announcement_text="输入无效，请重新选择。",
                action=None,
                action_target=None,
            )

        if current.node_type == NodeType.TRANSFER_AGENT:
            return IVRStepResult(
                call_id=data.call_id,
                current_node_id=current.id,
                next_node_id=None,
                node_type=NodeTypeEnum.TRANSFER_AGENT,
                announcement_text=current.announcement_text,
                action="transfer_agent",
                action_target=current.transfer_target,
            )

        if current.node_type == NodeType.TRANSFER_QUEUE:
            return IVRStepResult(
                call_id=data.call_id,
                current_node_id=current.id,
                next_node_id=None,
                node_type=NodeTypeEnum.TRANSFER_QUEUE,
                announcement_text=current.announcement_text,
                action="transfer_queue",
                action_target=current.queue_id,
            )

        if current.node_type == NodeType.VOICEMAIL:
            return IVRStepResult(
                call_id=data.call_id,
                current_node_id=current.id,
                next_node_id=None,
                node_type=NodeTypeEnum.VOICEMAIL,
                announcement_text=current.announcement_text,
                action="voicemail",
                action_target=current.transfer_target,
            )

        return IVRStepResult(
            call_id=data.call_id,
            current_node_id=current.id,
            next_node_id=None,
            node_type=NodeTypeEnum.HANGUP,
            announcement_text="通话结束。",
            action="hangup",
            action_target=None,
        )

    async def _resolve_menu(self, node: IVRNode, dtmf: str):
        from sqlalchemy import select
        result = await self.db.execute(
            select(IVRNode).where(
                IVRNode.parent_id == node.id,
                IVRNode.dtmf_key == dtmf,
            )
        )
        return result.scalar_one_or_none()

    async def get_root_node(self, flow_id: str) -> IVRNode | None:
        flow = await self.db.get(IVRFlow, flow_id)
        if not flow or not flow.root_node_id:
            return None
        return await self.db.get(IVRNode, flow.root_node_id)
