import sys
import types
from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.testclient import TestClient


# The OpenDerisk package uses an internal pydantic re-export. Keep these tests
# runnable against the isolated extension package as well as the monorepo.
derisk = types.ModuleType("derisk")
derisk_private = types.ModuleType("derisk._private")
derisk_pydantic = types.ModuleType("derisk._private.pydantic")
derisk_pydantic.BaseModel = BaseModel
derisk_pydantic.ConfigDict = ConfigDict
derisk_pydantic.Field = Field
derisk_pydantic.model_validator = model_validator
sys.modules.setdefault("derisk", derisk)
sys.modules.setdefault("derisk._private", derisk_private)
sys.modules.setdefault("derisk._private.pydantic", derisk_pydantic)

sys.path.insert(
    0,
    str(
        Path(__file__).parents[1]
        / "packages"
        / "derisk-ext"
        / "src"
    ),
)

from derisk_ext.mcp.gateway import MCPGateway, McpserverParam  # noqa: E402
from derisk_ext.mcp.types import ServerSettings  # noqa: E402


def gateway_app(auth_tokens=None):
    settings = ServerSettings(
        host="127.0.0.1",
        port=8765,
        debug=False,
        log_level="INFO",
        sse_path="/mcp/sse",
        message_path="/mcp/messages",
    )
    return MCPGateway(settings=settings, auth_tokens=auth_tokens or []).create_starlette_app()


def test_empty_token_backend_fails_closed():
    client = TestClient(gateway_app())

    assert client.get("/mcp/sse").status_code == 401
    assert client.post("/mcp/messages/").status_code == 401


def test_invalid_token_is_rejected():
    client = TestClient(gateway_app(["expected-token"]))

    assert client.get(
        "/mcp/sse", headers={"Authorization": "Bearer wrong-token"}
    ).status_code == 401


def test_default_host_is_loopback():
    assert McpserverParam().host == "127.0.0.1"
from fastapi import FastAPI
from derisk_ext.mcp.gateway import run_mcp_port  # noqa: E402

def test_external_bind_requires_authentication_tokens():
    with pytest.raises(ValueError, match="authentication tokens are required"):
        run_mcp_port(
            FastAPI(),
            McpserverParam(host="0.0.0.0"),
        )
