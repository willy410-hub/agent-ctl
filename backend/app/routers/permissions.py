"""Routes for managing reusable permission policies."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_admin_key
from app.models.permission_policy import PermissionPolicy
from app.schemas.permission import PermissionPolicyCreate, PermissionPolicyRead

router = APIRouter(prefix="/v1/permission-policies", tags=["permissions"])


@router.post("", response_model=PermissionPolicyRead, dependencies=[Depends(require_admin_key)])
async def create_policy(payload: PermissionPolicyCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(PermissionPolicy).where(PermissionPolicy.name == payload.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Policy '{payload.name}' already exists.")

    policy = PermissionPolicy(**payload.model_dump())
    db.add(policy)
    await db.commit()
    await db.refresh(policy)
    return policy


@router.get("", response_model=list[PermissionPolicyRead])
async def list_policies(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(PermissionPolicy).order_by(PermissionPolicy.created_at))
    return result.scalars().all()


@router.get("/{name}", response_model=PermissionPolicyRead)
async def get_policy(name: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(PermissionPolicy).where(PermissionPolicy.name == name))
    policy = result.scalar_one_or_none()
    if policy is None:
        raise HTTPException(status_code=404, detail=f"Policy '{name}' not found.")
    return policy
