"""Shared FastAPI dependencies."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_db
from app.security import DemoUser, current_user

SessionDep = Annotated[Session, Depends(get_db)]


def effective_settings(session: SessionDep) -> Settings:
    """Base settings with the as-of date of the active dataset (see services/dataset.py)."""
    from app.services.dataset import effective_settings as _effective

    return _effective(session, get_settings())


SettingsDep = Annotated[Settings, Depends(effective_settings)]
UserDep = Annotated[DemoUser, Depends(current_user)]


def request_id(request: Request) -> str | None:
    rid = getattr(request.state, "request_id", None)
    return str(rid) if rid else None


RequestIdDep = Annotated[str | None, Depends(request_id)]

PAGE_SIZE_MAX = 100
