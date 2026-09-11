"""Pydantic schemas for permission policies."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PermissionPolicyCreate(BaseModel):
    """Request body for creating a new permission policy."""

    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    allowed_tools: list[str] = Field(default_factory=list)
    allowed_mcp_servers: list[str] = Field(default_factory=list)


class PermissionPolicyRead(BaseModel):
    """Response shape for a permission policy."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    allowed_tools: list[str]
    allowed_mcp_servers: list[str]
    created_at: datetime
