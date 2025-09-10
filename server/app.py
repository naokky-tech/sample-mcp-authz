# server/app.py
import os
import requests
from typing import List, Dict, Any
from mcp.server.fastmcp import FastMCP, Context

AUTHZ_BACKEND = os.getenv("AUTHZ_BACKEND", "cerbos")  # or "opa"
CERBOS_URL = os.getenv("CERBOS_URL", "http://localhost:3592")
OPA_URL = os.getenv("OPA_URL", "http://localhost:8181")

mcp = FastMCP("MCP AuthZ Demo")

def check_with_cerbos(principal: Dict[str, Any], client: Dict[str, str], tool: Dict[str, str], args: Dict[str, Any]) -> dict:
    payload = {
        "principal": principal,
        "resources": [{
            "resource": {
                "kind": "mcp.tool",
                "attr": {"client": client, "tool": tool, "args": args}
            },
            "actions": ["invoke"]
        }]
    }
    r = requests.post(f"{CERBOS_URL}/api/check/resources", json=payload, timeout=5)
    r.raise_for_status()
    body = r.json()
    decision = body["results"][0]["actions"]["invoke"]
    return {"allowed": decision == "EFFECT_ALLOW", "raw": body}

def check_with_opa(principal: Dict[str, Any], client: Dict[str, str], tool: Dict[str, str], args: Dict[str, Any]) -> dict:
    payload = {"input": {"principal": principal, "client": client, "tool": tool, "args": args}}
    r = requests.post(f"{OPA_URL}/v1/data/mcp/authz/allow", json=payload, timeout=5)
    r.raise_for_status()
    res = r.json().get("result", {})
    return {"allowed": bool(res.get("result")), "raw": res}

def authorize(principal: Dict[str, Any], client: Dict[str, str], tool: Dict[str, str], args: Dict[str, Any]):
    if AUTHZ_BACKEND.lower() == "cerbos":
        return check_with_cerbos(principal, client, tool, args)
    return check_with_opa(principal, client, tool, args)

@mcp.tool()
def start_instances(region: str, instance_ids: List[str], ctx: Context) -> Dict[str, Any]:
    """Start EC2 instances (demo)."""
    principal = {"id": "user-123", "roles": ["dev"]}

    # MCP initialize で受け取った clientInfo をコンテキストから取得
    client = {"name": "unknown", "version": "unknown"}
    try:
        cp = getattr(ctx.session, "client_params", None)
        if cp and getattr(cp, "clientInfo", None):
            client = {
                "name": getattr(cp.clientInfo, "name", "unknown"),
                "version": getattr(cp.clientInfo, "version", "unknown"),
            }
    except Exception:
        pass

    tool = {"name": "aws.ec2.start_instances"}
    args = {"region": region, "instance_ids": instance_ids}

    decision = authorize(principal, client, tool, args)
    if not decision["allowed"]:
        raise PermissionError(f"Denied by policy: {decision['raw']}")
    return {"started": instance_ids, "region": region, "by": principal["id"]}

if __name__ == "__main__":
    # stdio で待ち受け（Inspector/Claude Desktop想定）
    mcp.run()
