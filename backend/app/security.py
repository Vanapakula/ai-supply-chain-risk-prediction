"""Demo persona identity and role checks — NOT production authentication (ADR-008, FR-021)."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Header, HTTPException

from app.constants import VIEWER, Persona

PERSONAS = frozenset(p.value for p in Persona)


class DemoUser:
    def __init__(self, persona: str) -> None:
        self.persona = persona

    @property
    def is_viewer(self) -> bool:
        return self.persona == VIEWER


def current_user(x_demo_user: str | None = Header(default=None)) -> DemoUser:
    """Absent header → read-only viewer; unknown value → 401."""
    if x_demo_user is None or x_demo_user == "":
        return DemoUser(VIEWER)
    if x_demo_user not in PERSONAS:
        raise HTTPException(
            status_code=401,
            detail="Unknown demo persona.",
            headers={"X-Error-Code": "unknown_persona"},
        )
    return DemoUser(x_demo_user)


def require_roles(*roles: str) -> Callable[[DemoUser], None]:
    allowed = frozenset(roles)

    def check(user: DemoUser) -> None:
        if user.persona not in allowed:
            raise HTTPException(
                status_code=403,
                detail=f"This action requires one of: {', '.join(sorted(allowed))}.",
                headers={"X-Error-Code": "forbidden"},
            )

    return check
