from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.monitor import MetricSnapshot, SLARecord
from app.schemas.monitor import MetricSnapshotRead, SLARecordRead, DashboardMetrics
from app.services.monitor import MonitorService

router = APIRouter(prefix="/monitor", tags=["Monitor"])


@router.post("/snapshots", response_model=MetricSnapshotRead, status_code=201)
async def collect_snapshot(queue_id: str | None = None, db: AsyncSession = Depends(get_db)):
    service = MonitorService(db)
    return await service.collect_snapshot(queue_id)


@router.get("/snapshots", response_model=list[MetricSnapshotRead])
async def list_snapshots(
    queue_id: str | None = None,
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db),
):
    query = select(MetricSnapshot).order_by(MetricSnapshot.snapshot_time.desc()).limit(limit)
    if queue_id:
        query = query.where(MetricSnapshot.queue_id == queue_id)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/dashboard", response_model=DashboardMetrics)
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    service = MonitorService(db)
    return await service.get_dashboard()


@router.get("/sla", response_model=SLARecordRead)
async def compute_sla(
    queue_id: str,
    period_start: datetime,
    period_end: datetime,
    db: AsyncSession = Depends(get_db),
):
    service = MonitorService(db)
    return await service.compute_sla(queue_id, period_start, period_end)


@router.get("/sla/history", response_model=list[SLARecordRead])
async def sla_history(
    queue_id: str | None = None,
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
):
    query = select(SLARecord).order_by(SLARecord.period_end.desc()).limit(limit)
    if queue_id:
        query = query.where(SLARecord.queue_id == queue_id)
    result = await db.execute(query)
    return result.scalars().all()
