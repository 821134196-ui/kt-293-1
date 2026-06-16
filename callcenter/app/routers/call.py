from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.call import CallSession, CallRecord
from app.schemas.call import (
    CallSessionCreate, CallSessionRead, CallActionRequest, CallActionResponse,
    CallRecordRead, CallRecordUpdate,
)
from app.services.call_session import CallSessionService

router = APIRouter(prefix="/calls", tags=["Call"])


@router.post("", response_model=CallSessionRead, status_code=201)
async def create_call(data: CallSessionCreate, db: AsyncSession = Depends(get_db)):
    service = CallSessionService(db)
    session = await service.create(data)
    return session


@router.get("", response_model=list[CallSessionRead])
async def list_calls(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CallSession))
    return result.scalars().all()


@router.get("/{call_id}", response_model=CallSessionRead)
async def get_call(call_id: str, db: AsyncSession = Depends(get_db)):
    service = CallSessionService(db)
    session = await service.get_by_call_id(call_id)
    if not session:
        raise HTTPException(404, "Call not found")
    return session


@router.post("/{call_id}/action", response_model=CallActionResponse)
async def call_action(call_id: str, data: CallActionRequest, db: AsyncSession = Depends(get_db)):
    service = CallSessionService(db)
    try:
        result = await service.action(
            call_id=call_id,
            action=data.action,
            target_agent_id=data.target_agent_id,
            target_number=data.target_number,
            reason=data.reason,
        )
        return result
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/{call_id}/record", response_model=CallRecordRead)
async def get_call_record(call_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CallRecord).where(CallRecord.call_id == call_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(404, "Call record not found")
    return record


@router.patch("/{call_id}/record", response_model=CallRecordRead)
async def update_call_record(call_id: str, data: CallRecordUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CallRecord).where(CallRecord.call_id == call_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(404, "Call record not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(record, k, v)
    await db.flush()
    await db.refresh(record)
    return record
