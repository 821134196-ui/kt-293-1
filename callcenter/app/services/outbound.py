from datetime import datetime

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.outbound import OutboundCampaign, OutboundTask, CampaignStatus, CampaignType, TaskStatus
from app.models.agent import Agent, AgentState
from app.config import settings


class OutboundService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def start_campaign(self, campaign_id: str) -> OutboundCampaign:
        campaign = await self.db.get(OutboundCampaign, campaign_id)
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        if campaign.status not in (CampaignStatus.DRAFT, CampaignStatus.PAUSED):
            raise ValueError(f"Cannot start campaign in {campaign.status.value} state")
        campaign.status = CampaignStatus.RUNNING
        campaign.started_at = datetime.utcnow()
        await self.db.flush()
        return campaign

    async def pause_campaign(self, campaign_id: str) -> OutboundCampaign:
        campaign = await self.db.get(OutboundCampaign, campaign_id)
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        if campaign.status != CampaignStatus.RUNNING:
            raise ValueError("Only running campaigns can be paused")
        campaign.status = CampaignStatus.PAUSED
        await self.db.flush()
        return campaign

    async def get_next_predictive_tasks(self, campaign_id: str, limit: int = 10) -> list[OutboundTask]:
        campaign = await self.db.get(OutboundCampaign, campaign_id)
        if not campaign or campaign.status != CampaignStatus.RUNNING:
            return []
        if campaign.campaign_type != CampaignType.PREDICTIVE:
            return []

        result = await self.db.execute(
            select(OutboundTask).where(
                OutboundTask.campaign_id == campaign_id,
                OutboundTask.status == TaskStatus.PENDING,
                OutboundTask.attempt_count < campaign.max_attempts,
            ).limit(limit)
        )
        return list(result.scalars().all())

    async def get_next_preview_task(self, campaign_id: str, agent_id: str) -> OutboundTask | None:
        campaign = await self.db.get(OutboundCampaign, campaign_id)
        if not campaign or campaign.status != CampaignStatus.RUNNING:
            return None
        if campaign.campaign_type != CampaignType.PREVIEW:
            return None

        result = await self.db.execute(
            select(OutboundTask).where(
                OutboundTask.campaign_id == campaign_id,
                OutboundTask.status == TaskStatus.PENDING,
                OutboundTask.attempt_count < campaign.max_attempts,
            ).limit(1)
        )
        task = result.scalar_one_or_none()
        if task:
            task.status = TaskStatus.DIALING
            task.assigned_agent_id = agent_id
            task.attempt_count += 1
            task.last_attempt_at = datetime.utcnow()
            await self.db.flush()
        return task

    async def check_compliance(self, phone_number: str, campaign: OutboundCampaign) -> str | None:
        if campaign.dnc_enabled:
            pass
        if campaign.max_calls_per_day > 0:
            today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            result = await self.db.execute(
                select(OutboundTask).where(
                    OutboundTask.phone_number == phone_number,
                    OutboundTask.campaign_id == campaign.id,
                    OutboundTask.last_attempt_at >= today_start,
                )
            )
            today_calls = len(result.scalars().all())
            if today_calls >= campaign.max_calls_per_day:
                return "frequency_exceeded"
        now_str = datetime.utcnow().strftime("%H:%M")
        if now_str < campaign.start_time or now_str > campaign.end_time:
            return "outside_calling_hours"
        return None

    async def mark_task_result(self, task_id: str, status: TaskStatus, result_code: str | None = None, result_notes: str | None = None) -> OutboundTask:
        task = await self.db.get(OutboundTask, task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        task.status = status
        task.result_code = result_code
        task.result_notes = result_notes
        if status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.SKIPPED):
            task.completed_at = datetime.utcnow()
        await self.db.flush()
        return task
