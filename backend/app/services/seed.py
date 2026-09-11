"""Seeds a few sensible default permission policies on first startup."""
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.logging import get_logger
from app.models.permission_policy import PermissionPolicy

logger = get_logger(__name__)

_DEFAULT_POLICIES = [
    {
        "name": "read-only-researcher",
        "description": "Can read and search code, but cannot write files or run commands.",
        "allowed_tools": ["read_file", "search_code"],
        "allowed_mcp_servers": [],
    },
    {
        "name": "full-write-dev",
        "description": "Full development access: read, write, search, run tests, run shell commands.",
        "allowed_tools": ["read_file", "write_file", "search_code", "run_tests", "run_shell", "git_diff"],
        "allowed_mcp_servers": ["filesystem", "github"],
    },
    {
        "name": "test-runner-only",
        "description": "Can only run the test suite — for CI-style verification tasks.",
        "allowed_tools": ["run_tests"],
        "allowed_mcp_servers": [],
    },
    {
        "name": "no-access",
        "description": "No tool or MCP access at all — the agent can only reason and respond directly.",
        "allowed_tools": [],
        "allowed_mcp_servers": [],
    },
]


async def seed_default_policies() -> None:
    """Insert the default policies if they don't already exist. Idempotent."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(PermissionPolicy.name))
        existing_names = set(result.scalars().all())

        created = 0
        for policy_data in _DEFAULT_POLICIES:
            if policy_data["name"] not in existing_names:
                db.add(PermissionPolicy(**policy_data))
                created += 1

        if created:
            await db.commit()
            logger.info("Seeded %d default permission policies.", created)
