"""Environment scope shared by the fleet endpoints (overview, incidents, analytics, daily checks ...).

The UI's environment switcher sends ``environment=PRD`` (or DEV, QAS ...) so every number on a page is computed for
that environment only. Omitting it, or sending an empty value, means every environment.
"""
from fastapi import HTTPException, Query

from ..services import systems


def environment_scope(environment: str | None = Query(
        None, max_length=10, description="Only systems of this environment (DEV, QAS, PRE, PRD, SBX, TRN, OTHER)")) -> str | None:
    try:
        return systems.normalise_environment(environment)
    except systems.SystemValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
