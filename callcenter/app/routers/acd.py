from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.acd import Queue, QueueOverflow, QueueEntry
from app.schemas.acd import (
    QueueCreate, QueueRead, QueueOverflowCreate, QueueOverflowRead,
    EnqueueRequest, QueueEntryRead, DequeueResult, OverflowResult,
)
from app.services.acd_router import ACDRouterService

router = APIRouter(prefix="/acd", tags=["ACD"])


@router.post("/queues", response_model=QueueRead, status_code=201)
async def create_queue(data: QueueCreate, db: AsyncSession = Depends(get_db)):
    q = Queue(**data.model_dump())
    db.add(q)
    await db.flush()
    await db.refresh(q)
    return q


@router.get("/queues", response_model=list[QueueRead])
async def list_queues(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Queue))
    return result.scalars().all()


@router.get("/queues/{queue_id}", response_model=QueueRead)
async def get_queue(queue_id: str, db: AsyncSession = Depends(get_db)):
    q = await db.get(Queue, queue_id)
    if not q:
        raise HTTPException(404, "Queue not found")
    return q


@router.post("/queues/{queue_id}/overflows", response_model=QueueOverflowRead, status_code=201)
async def add_overflow(queue_id: str, data: QueueOverflowCreate, db: AsyncSession = Depends(get_db)):
    q = await db.get(Queue, queue_id)
    if not q:
        raise HTTPException(404, "Queue not found")
    overflow = QueueOverflow(queue_id=queue_id, **data.model_dump())
    db.add(overflow)
    await db.flush()
    await db.refresh(overflow)
    return overflow


@router.get("/queues/{queue_id}/entries", response_model=list[QueueEntryRead])
async def list_queue_entries(queue_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(QueueEntry).where(QueueEntry.queue_id == queue_id))
    return result.scalars().all()


@router.post("/enqueue", response_model=QueueEntryRead, status_code=201)
async def enqueue_call(data: EnqueueRequest, db: AsyncSession = Depends(get_db)):
    service = ACDRouterService(db)
    try:
        entry = await service.enqueue(data)
        return entry
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/dequeue/{queue_id}", response_model=DequeueResult)
async def dequeue_call(queue_id: str, db: AsyncSession = Depends(get_db)):
    service = ACDRouterService(db)
    result = await service.dequeue(queue_id)
    if not result:
        raise HTTPException(404, "No available entry-agent pair")
    return result


@router.post("/check-timeouts", response_model=list[OverflowResult])
async def check_timeouts(db: AsyncSession = Depends(get_db)):
    service = ACDRouterService(db)
    return await service.check_timeouts()
