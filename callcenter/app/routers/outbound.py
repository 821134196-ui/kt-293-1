from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.outbound import OutboundCampaign, OutboundTask
from app.schemas.outbound import (
    CampaignCreate, CampaignRead, CampaignStatusUpdate,
    OutboundTaskCreate, OutboundTaskBulkCreate, OutboundTaskRead,
    OutboundTaskUpdate, PreviewDialResult, TaskStatusEnum,
)
from app.services.outbound import OutboundService

router = APIRouter(prefix="/outbound", tags=["Outbound"])


@router.post("/campaigns", response_model=CampaignRead, status_code=201)
async def create_campaign(data: CampaignCreate, db: AsyncSession = Depends(get_db)):
    campaign = OutboundCampaign(**data.model_dump())
    db.add(campaign)
    await db.flush()
    await db.refresh(campaign)
    return campaign


@router.get("/campaigns", response_model=list[CampaignRead])
async def list_campaigns(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(OutboundCampaign))
    return result.scalars().all()


@router.get("/campaigns/{campaign_id}", response_model=CampaignRead)
async def get_campaign(campaign_id: str, db: AsyncSession = Depends(get_db)):
    campaign = await db.get(OutboundCampaign, campaign_id)
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    return campaign


@router.post("/campaigns/{campaign_id}/start", response_model=CampaignRead)
async def start_campaign(campaign_id: str, db: AsyncSession = Depends(get_db)):
    service = OutboundService(db)
    try:
        return await service.start_campaign(campaign_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/campaigns/{campaign_id}/pause", response_model=CampaignRead)
async def pause_campaign(campaign_id: str, db: AsyncSession = Depends(get_db)):
    service = OutboundService(db)
    try:
        return await service.pause_campaign(campaign_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/campaigns/{campaign_id}/tasks", response_model=list[OutboundTaskRead], status_code=201)
async def add_tasks(campaign_id: str, data: OutboundTaskBulkCreate, db: AsyncSession = Depends(get_db)):
    campaign = await db.get(OutboundCampaign, campaign_id)
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    tasks = []
    for t in data.tasks:
        task = OutboundTask(campaign_id=campaign_id, **t.model_dump())
        db.add(task)
        tasks.append(task)
    await db.flush()
    for task in tasks:
        await db.refresh(task)
    return tasks


@router.get("/campaigns/{campaign_id}/tasks", response_model=list[OutboundTaskRead])
async def list_tasks(campaign_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(OutboundTask).where(OutboundTask.campaign_id == campaign_id))
    return result.scalars().all()


@router.post("/campaigns/{campaign_id}/predictive-dial", response_model=list[OutboundTaskRead])
async def predictive_dial(campaign_id: str, limit: int = 10, db: AsyncSession = Depends(get_db)):
    service = OutboundService(db)
    tasks = await service.get_next_predictive_tasks(campaign_id, limit)
    return tasks


@router.post("/campaigns/{campaign_id}/preview-dial", response_model=PreviewDialResult)
async def preview_dial(campaign_id: str, agent_id: str, db: AsyncSession = Depends(get_db)):
    service = OutboundService(db)
    task = await service.get_next_preview_task(campaign_id, agent_id)
    if not task:
        raise HTTPException(404, "No pending tasks available")
    campaign = await db.get(OutboundCampaign, campaign_id)
    return PreviewDialResult(
        task_id=task.id,
        phone_number=task.phone_number,
        contact_name=task.contact_name,
        script_text=campaign.script_text if campaign else None,
        campaign_name=campaign.name if campaign else "",
    )


@router.patch("/tasks/{task_id}", response_model=OutboundTaskRead)
async def update_task(task_id: str, data: OutboundTaskUpdate, db: AsyncSession = Depends(get_db)):
    service = OutboundService(db)
    try:
        from app.models.outbound import TaskStatus
        status = TaskStatus.COMPLETED if data.result_code else None
        return await service.mark_task_result(task_id, status, data.result_code, data.result_notes)
    except ValueError as e:
        raise HTTPException(400, str(e))
