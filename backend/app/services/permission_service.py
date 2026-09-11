"""Permission policy lookup and resolution."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentGrant
from app.models.permission_policy import PermissionPolicy


async def get_policy_by_name(db: AsyncSession, name: str) -> PermissionPolicy | None:
    stmt = select(PermissionPolicy).where(PermissionPolicy.name == name)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


def resolve_grant(policy: PermissionPolicy) -> AgentGrant:
    """Snapshot a PermissionPolicy into the immutable AgentGrant a provider receives."""
    return AgentGrant(
        allowed_tools=list(policy.allowed_tools),
        allowed_mcp_servers=list(policy.allowed_mcp_servers),
    )
