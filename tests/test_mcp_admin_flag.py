"""The Spark: ``execute_code``'s admin flag must come from the caller's identity.

It was read from ``arguments``, which the client writes, so any authenticated
caller could run code by sending ``__admin__: true``.
"""

import pytest

from src.mcp import server
from src.mcp import tools as _tools  # noqa: F401  (registers execute_code)


def _call(arguments):
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "execute_code", "arguments": arguments},
    }


@pytest.mark.asyncio
async def test_client_supplied_admin_flag_is_ignored():
    reply = await server.handle_rpc(_call({"code": "6 * 7", "__admin__": True}))
    assert "restricted to admin" in str(reply)
    assert "42" not in str(reply)


@pytest.mark.asyncio
async def test_admin_identity_still_runs_code():
    token = _tools.caller_is_admin.set(True)
    try:
        reply = await server.handle_rpc(_call({"code": "6 * 7"}))
    finally:
        _tools.caller_is_admin.reset(token)
    assert "restricted to admin" not in str(reply)
    assert "42" in str(reply)


@pytest.mark.parametrize(("role", "allowed"), [("admin", True), ("user", False), (None, False)])
def test_rpc_route_takes_admin_from_the_authenticated_role(role, allowed):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    app = FastAPI()
    app.include_router(server.router)
    app.dependency_overrides[server.get_current_user] = lambda: {"sub": "u1", "role": role}
    body = _call({"code": "6 * 7", "__admin__": True})

    reply = TestClient(app).post("/mcp/rpc", json=body).text

    assert ("restricted to admin" not in reply) is allowed
