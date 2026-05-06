"""Network-scope middleware: tailnet-or-lan only; soft user attribution via ?as= cookie."""
from __future__ import annotations

import ipaddress

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


_TAILNET = ipaddress.ip_network("100.64.0.0/10")
_LAN = ipaddress.ip_network("192.168.0.0/16")
_LOCALHOST = {"127.0.0.1", "::1", "testclient"}


def _is_allowed(remote: str) -> bool:
    if remote in _LOCALHOST:
        return True
    try:
        ip = ipaddress.ip_address(remote)
    except ValueError:
        return False
    return ip in _TAILNET or ip in _LAN


class AuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, mode: str = "tailnet-or-lan") -> None:
        super().__init__(app)
        self.mode = mode

    async def dispatch(self, request, call_next):
        if self.mode != "open":
            client = request.client.host if request.client else "unknown"
            if not _is_allowed(client):
                return Response("forbidden", status_code=403)

        response: Response = await call_next(request)
        as_who = request.query_params.get("as")
        if as_who in ("kyle", "jessie"):
            response.set_cookie(
                "rcpdb_user", as_who,
                max_age=60 * 60 * 24 * 365, samesite="lax",
            )
        return response
