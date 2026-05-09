"""Streamable HTTP transport for jdocmunch-mcp.

Local-only by design. Bind to 127.0.0.1. If you need remote access, terminate
TLS and authentication at a reverse proxy — that is out of scope here.
"""
from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from starlette.applications import Starlette


_EXTRA_HINT = (
    "HTTP transport requires the 'http' extra. Install with: "
    "pip install 'jdocmunch-mcp[http]'"
)


def build_app(*, path: str = "/mcp", json_response: bool = False) -> "Starlette":
    """Build a Starlette ASGI app exposing the MCP server over Streamable HTTP."""
    try:
        from starlette.applications import Starlette
        from starlette.responses import JSONResponse
        from starlette.routing import Mount, Route
    except ImportError as e:
        raise ImportError(_EXTRA_HINT) from e

    from mcp.server.streamable_http_manager import StreamableHTTPSessionManager

    from . import __version__
    from .server import server as mcp_server

    manager = StreamableHTTPSessionManager(
        app=mcp_server,
        json_response=json_response,
    )

    async def handle_mcp(scope, receive, send):
        await manager.handle_request(scope, receive, send)

    async def healthz(_request):
        return JSONResponse({"ok": True, "version": __version__})

    @contextlib.asynccontextmanager
    async def lifespan(_app):
        async with manager.run():
            yield

    return Starlette(
        debug=False,
        routes=[
            Route("/healthz", endpoint=healthz, methods=["GET"]),
            Mount(path, app=handle_mcp),
        ],
        lifespan=lifespan,
    )


def run(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    path: str = "/mcp",
    json_response: bool = False,
    log_level: str = "info",
) -> None:
    """Run the HTTP server with uvicorn (blocking)."""
    try:
        import uvicorn
    except ImportError as e:
        raise ImportError(_EXTRA_HINT) from e

    app = build_app(path=path, json_response=json_response)
    uvicorn.run(app, host=host, port=port, log_level=log_level)
