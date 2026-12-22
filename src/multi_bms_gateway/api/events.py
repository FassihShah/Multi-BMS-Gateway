"""Paged event reads and the separately authorized export."""

import base64
import binascii
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from hmac import compare_digest
from typing import Annotated, Any

from fastapi import APIRouter, Header, Query, Response
from pydantic import BaseModel

from ..core.clock import Clock
from ..diagnostics.event_store import (
    Event,
    EventStore,
    EventWriter,
    StorageUnavailable,
)
from ..diagnostics.recorder import EventRecorder
from .errors import ApiError


@dataclass(frozen=True)
class ExportPolicy:
    """`credential` of None disables export. Limits are deployment settings."""

    credential: str | None
    max_rows: int
    max_bytes: int
    max_range_s: float
    requests_per_minute: int


@dataclass
class Events:
    store: EventStore
    writer: EventWriter
    export: ExportPolicy
    audit: EventRecorder
    clock: Clock


def event_router(events: Events) -> APIRouter:
    router = APIRouter(prefix="/api/v1/events")
    recent: deque[float] = deque()

    @router.get("")
    def page(
        cursor: Annotated[str | None, Query(max_length=40)] = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ) -> dict[str, Any]:
        before = None if cursor is None else _decode(cursor)
        try:
            found, position, expired = events.store.page(before, limit)
        except StorageUnavailable as error:
            raise ApiError(503, "event_storage_unavailable") from error
        if expired:
            raise ApiError(410, "cursor_expired")
        return {
            "events": [e.model_dump(mode="json") for e in found],
            "next_cursor": None if position is None else _encode(position),
        }

    def deny(status: int, code: str) -> ApiError:
        events.audit.record("export_attempt", "warning", outcome=code)
        return ApiError(status, code)

    @router.get("/export")
    def export(
        start: Annotated[datetime, Query()],
        end: Annotated[datetime, Query()],
        authorization: Annotated[str | None, Header()] = None,
    ) -> Response:
        policy = events.export
        now = events.clock.monotonic()
        while recent and now - recent[0] >= 60:
            recent.popleft()
        # Counted before the credential check, so guessing is limited too.
        if len(recent) >= policy.requests_per_minute:
            raise ApiError(429, "rate_limited")
        recent.append(now)

        if authorization is None:
            raise deny(401, "credential_required")
        supplied = authorization.removeprefix("Bearer ")
        if policy.credential is None or not compare_digest(
            supplied.encode(), policy.credential.encode()
        ):
            raise deny(403, "export_denied")
        if start.tzinfo is None or end.tzinfo is None or start >= end:
            raise deny(422, "invalid_range")
        if end - start > timedelta(seconds=policy.max_range_s):
            raise deny(422, "range_too_long")
        try:
            found = events.store.between(start, end, policy.max_rows + 1)
        except StorageUnavailable as error:
            raise deny(503, "event_storage_unavailable") from error
        if len(found) > policy.max_rows:
            raise deny(422, "too_many_rows")
        body = _Export(
            start=start, end=end, count=len(found), events=found
        ).model_dump_json()
        if len(body.encode()) > policy.max_bytes:
            raise deny(422, "too_many_bytes")
        events.audit.record("export_attempt", outcome="allowed", rows=str(len(found)))
        return Response(
            body,
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="events.json"'},
        )

    return router


class _Export(BaseModel):
    start: datetime
    end: datetime
    count: int
    events: list[Event]


def _encode(position: int) -> str:
    return base64.urlsafe_b64encode(str(position).encode()).decode()


def _decode(cursor: str) -> int:
    try:
        position = int(base64.urlsafe_b64decode(cursor.encode()).decode())
    except (ValueError, binascii.Error) as error:
        raise ApiError(422, "invalid_cursor") from error
    if not 0 < position < 2**62:
        raise ApiError(422, "invalid_cursor")
    return position
