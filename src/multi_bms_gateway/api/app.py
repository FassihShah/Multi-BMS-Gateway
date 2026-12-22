"""GET-only views of published snapshots. Nothing here can change the gateway."""

from collections.abc import Awaitable, Callable
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from ..core.models import DeviceSnapshot
from ..diagnostics.snapshots import Published, Publisher
from ..safety.evaluator import Decision
from .dashboard import dashboard_router
from .errors import ApiError
from .events import Events, event_router

LOCAL_HOSTS = ["127.0.0.1", "localhost"]
_Json = dict[str, Any]


def create_app(publisher: Publisher, events: Events | None = None) -> FastAPI:
    # The interactive docs pages load assets from the internet, so they are off.
    app = FastAPI(title="Gateway diagnostics", docs_url=None, redoc_url=None)

    @app.middleware("http")
    async def no_store(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)

    @app.exception_handler(ApiError)
    async def api_error(request: Request, error: ApiError) -> JSONResponse:
        return JSONResponse(
            {"code": error.code, "request_id": uuid4().hex}, status_code=error.status
        )

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, error: RequestValidationError) -> JSONResponse:
        # The default body echoes the input; this one does not.
        return JSONResponse(
            {"code": "invalid_parameter", "request_id": uuid4().hex}, status_code=422
        )

    app.include_router(dashboard_router())
    if events is not None:
        app.include_router(event_router(events))

    def latest() -> Published:
        published = publisher.latest()
        if published is None:
            raise ApiError(503, "no_snapshot_yet")
        return published

    def envelope(published: Published) -> _Json:
        return {
            "run_id": published.snapshot.run_id,
            "revision": published.snapshot.revision,
            "taken_at": published.snapshot.taken_at.isoformat(),
            "snapshot_age_s": publisher.age_s(published),
            # False means: treat everything below as last reported, not as now.
            "current": publisher.is_current(published),
        }

    @app.get("/health")
    def health() -> JSONResponse:
        published = publisher.latest()
        ok = published is not None and publisher.is_current(published)
        return JSONResponse(
            {
                "process": "ok",
                "worker": "failed" if publisher.worker_failed else "running",
                "snapshot_age_s": publisher.age_s(published) if published else None,
                "event_history": _history(),
            },
            status_code=200 if ok else 503,
        )

    @app.get("/api/v1/overview")
    def overview() -> _Json:
        """Everything the dashboard shows, from one snapshot so parts agree."""
        published = latest()
        return (
            _inverter(published)
            | envelope(published)
            | {
                "mode": published.decision.source_mode,
                "physical_transmission": "unavailable",
                "worker": "failed" if publisher.worker_failed else "running",
                "event_history": _history(),
                "devices": [_device(d) for d in published.snapshot.devices],
                "aggregate": None
                if published.aggregate is None
                else published.aggregate.model_dump(mode="json"),
            }
        )

    def _history() -> _Json | None:
        if events is None:
            return None
        return {
            "degraded": events.writer.degraded,
            "write_errors": events.writer.write_errors,
            "dropped": events.writer.dropped,
        }

    @app.get("/api/v1/gateway")
    def gateway() -> _Json:
        published = latest()
        decision = published.decision
        return envelope(published) | {
            "mode": decision.source_mode,
            "destination": "in-process",
            "physical_transmission": "unavailable",
            "safety_state": decision.state,
            "interfaces": [
                {
                    "interface": d.interface,
                    "device_id": d.device_id,
                    "health": d.health,
                }
                for d in published.snapshot.devices
            ],
        }

    @app.get("/api/v1/batteries")
    def batteries() -> _Json:
        published = latest()
        return envelope(published) | {
            "devices": [_device(d) for d in published.snapshot.devices]
        }

    @app.get("/api/v1/batteries/{device_id}")
    def battery(device_id: str) -> _Json:
        published = latest()
        for device in published.snapshot.devices:
            if device.device_id == device_id:
                return envelope(published) | {"device": _device(device)}
        raise ApiError(404, "unknown_device")

    @app.get("/api/v1/aggregate")
    def composed() -> _Json:
        published = latest()
        if published.aggregate is None:
            decision = published.decision
            assert isinstance(decision, Decision)
            return envelope(published) | {
                "kind": "single_device",
                "source_device_id": decision.source_device_id,
            }
        return envelope(published) | {
            "kind": "synthetic_aggregate",
            **published.aggregate.model_dump(mode="json"),
        }

    @app.get("/api/v1/inverter")
    def inverter() -> _Json:
        published = latest()
        return envelope(published) | _inverter(published)

    return app


def _inverter(published: Published) -> _Json:
    submission = published.last_submission
    return {
        "profile_id": published.profile_id,
        "peer": "synthetic, in-process",
        "destination": "in-process",
        "decision": published.decision.model_dump(mode="json"),
        "last_submission": None
        if submission is None
        else {
            "submitted": submission.submitted,
            "reason": submission.reason,
            "device_revision": submission.device_revision,
        },
        # last_submission is history; this says whether a reply went out just now.
        "replied_this_cycle": published.replied_this_cycle,
        "replies_sent": published.replies_sent,
        "last_reply_received_by_peer": None
        if published.last_reply is None
        else dict(published.last_reply),
    }


def _device(device: DeviceSnapshot) -> _Json:
    body = device.model_dump(mode="json")
    body["fields"] = dict(body["fields"])
    return body
