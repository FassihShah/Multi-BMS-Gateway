"""Serves the dashboard's own files. They hold no data and accept no input."""

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

_STATIC = Path(__file__).with_name("static")
_FILES = {
    "/": ("index.html", "text/html"),
    "/assets/app.js": ("app.js", "text/javascript"),
    "/assets/styles.css": ("styles.css", "text/css"),
}
# Own origin only: the page works offline and loads nothing from elsewhere.
POLICY = (
    "default-src 'self'; img-src data:; object-src 'none'; base-uri 'none'; "
    "form-action 'none'; frame-ancestors 'none'"
)


def dashboard_router() -> APIRouter:
    router = APIRouter()
    for route, (name, media_type) in _FILES.items():
        # Fixed paths only, so no request can name a file.
        router.add_api_route(route, _serve(name, media_type), include_in_schema=False)
    return router


def _serve(name: str, media_type: str) -> Callable[[], FileResponse]:
    def endpoint() -> FileResponse:
        return FileResponse(
            _STATIC / name,
            media_type=media_type,
            headers={
                "Content-Security-Policy": POLICY,
                "X-Content-Type-Options": "nosniff",
            },
        )

    return endpoint
