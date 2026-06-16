from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.ivr import IVRFlow, IVRNode
from app.schemas.ivr import (
    IVRFlowCreate, IVRFlowRead, IVRFlowUpdate,
    IVRNodeCreate, IVRNodeRead, DTMFInput, IVRStepResult,
)
from app.services.ivr_engine import IVREngine

router = APIRouter(prefix="/ivr", tags=["IVR"])


@router.post("/flows", response_model=IVRFlowRead, status_code=201)
async def create_flow(data: IVRFlowCreate, db: AsyncSession = Depends(get_db)):
    flow = IVRFlow(**data.model_dump())
    db.add(flow)
    await db.flush()
    await db.refresh(flow)
    return flow


@router.get("/flows", response_model=list[IVRFlowRead])
async def list_flows(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(IVRFlow))
    return result.scalars().all()


@router.get("/flows/{flow_id}", response_model=IVRFlowRead)
async def get_flow(flow_id: str, db: AsyncSession = Depends(get_db)):
    flow = await db.get(IVRFlow, flow_id)
    if not flow:
        raise HTTPException(404, "Flow not found")
    return flow


@router.patch("/flows/{flow_id}", response_model=IVRFlowRead)
async def update_flow(flow_id: str, data: IVRFlowUpdate, db: AsyncSession = Depends(get_db)):
    flow = await db.get(IVRFlow, flow_id)
    if not flow:
        raise HTTPException(404, "Flow not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(flow, k, v)
    await db.flush()
    await db.refresh(flow)
    return flow


@router.post("/flows/{flow_id}/nodes", response_model=IVRNodeRead, status_code=201)
async def add_node(flow_id: str, data: IVRNodeCreate, db: AsyncSession = Depends(get_db)):
    flow = await db.get(IVRFlow, flow_id)
    if not flow:
        raise HTTPException(404, "Flow not found")
    node = IVRNode(flow_id=flow_id, **data.model_dump())
    db.add(node)
    await db.flush()
    await db.refresh(node)
    return node


@router.get("/flows/{flow_id}/nodes", response_model=list[IVRNodeRead])
async def list_nodes(flow_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(IVRNode).where(IVRNode.flow_id == flow_id))
    return result.scalars().all()


@router.post("/navigate", response_model=IVRStepResult)
async def navigate_ivr(data: DTMFInput, db: AsyncSession = Depends(get_db)):
    engine = IVREngine(db)
    result = await engine.step(data)
    return result
