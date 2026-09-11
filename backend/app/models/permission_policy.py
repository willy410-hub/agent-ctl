"""
Reusable, named permission policies.

Rather than granting ad-hoc tool/MCP access per run, operators define
named policies once (e.g. "read-only-researcher", "full-write-dev") and
attach one to each run at dispatch time. AgentRun stores a snapshot of
the resolved permissions (see AgentRun.allowed_tools) so that editing a
policy later never silently changes what a past run was actually
allowed to do — an auditability property that matters for any
production permissions system.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class PermissionPolicy(Base):
    """A named, reusable set of tool and MCP-server grants."""

    __tablename__ = "permission_policies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    allowed_tools: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    allowed_mcp_servers: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
