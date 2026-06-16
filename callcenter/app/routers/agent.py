from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.agent import Agent, SkillGroup, AgentSkill, AgentState, VALID_TRANSITIONS
from app.schemas.agent import (
    AgentCreate, AgentRead, AgentStateChange, AgentStateRead,
    SkillGroupCreate, SkillGroupRead, AgentSkillCreate, AgentSkillRead,
)

router = APIRouter(prefix="/agents", tags=["Agent"])


@router.post("", response_model=AgentRead, status_code=201)
async def create_agent(data: AgentCreate, db: AsyncSession = Depends(get_db)):
    agent = Agent(**data.model_dump())
    db.add(agent)
    await db.flush()
    await db.refresh(agent)
    return agent


@router.get("", response_model=list[AgentRead])
async def list_agents(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent))
    return result.scalars().all()


@router.get("/{agent_id}", response_model=AgentRead)
async def get_agent(agent_id: str, db: AsyncSession = Depends(get_db)):
    agent = await db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    return agent


@router.post("/{agent_id}/state", response_model=AgentStateRead)
async def change_state(agent_id: str, data: AgentStateChange, db: AsyncSession = Depends(get_db)):
    agent = await db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")

    from_state = AgentState(agent.state.value)
    to_state = AgentState(data.target_state.value)

    allowed = VALID_TRANSITIONS.get(from_state, set())
    if to_state not in allowed:
        raise HTTPException(400, f"Cannot transition from {from_state.value} to {to_state.value}")

    previous = AgentState(agent.state.value)
    agent.state = to_state
    from datetime import datetime
    agent.state_changed_at = datetime.utcnow()
    await db.flush()

    return AgentStateRead(
        agent_id=agent.id,
        previous_state=previous.value,
        current_state=to_state.value,
        changed_at=agent.state_changed_at,
    )


@router.post("/skill-groups", response_model=SkillGroupRead, status_code=201)
async def create_skill_group(data: SkillGroupCreate, db: AsyncSession = Depends(get_db)):
    sg = SkillGroup(**data.model_dump())
    db.add(sg)
    await db.flush()
    await db.refresh(sg)
    return sg


@router.get("/skill-groups", response_model=list[SkillGroupRead])
async def list_skill_groups(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SkillGroup))
    return result.scalars().all()


@router.post("/{agent_id}/skills", response_model=AgentSkillRead, status_code=201)
async def assign_skill(agent_id: str, data: AgentSkillCreate, db: AsyncSession = Depends(get_db)):
    agent = await db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    skill = AgentSkill(agent_id=agent_id, **data.model_dump())
    db.add(skill)
    await db.flush()
    await db.refresh(skill)
    return skill


@router.get("/{agent_id}/skills", response_model=list[AgentSkillRead])
async def list_agent_skills(agent_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AgentSkill).where(AgentSkill.agent_id == agent_id))
    return result.scalars().all()
