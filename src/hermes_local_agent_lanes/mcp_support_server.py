from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

SERVER_NAME = os.environ.get("LOCAL_AGENT_LANE_SERVER_NAME", "local-support-lane")
SERVER_VERSION = "0.1.0"
PROTOCOL_VERSION = os.environ.get("MCP_PROTOCOL_VERSION", "2024-11-05")

LOCAL_MODEL_URL = os.environ.get("LOCAL_MODEL_BASE_URL", "http://127.0.0.1:18085/v1/chat/completions")
LOCAL_MODEL_NAME = os.environ.get("LOCAL_MODEL_NAME", "local-mlx-model")

BOUNDARY_RESPONSE = os.environ.get("LOCAL_AGENT_LANE_BOUNDARY_RESPONSE", "TASK_REQUIRES_OWNER_AGENT")

SYSTEM_PROMPT = os.environ.get(
    "LOCAL_AGENT_LANE_SYSTEM_PROMPT",
    "You are a local low-risk support model. Return only the final answer. "
    "Allowed tasks: summary, classification, critique, draft, simple code explanation, "
    "and read-only long-context compression. Forbidden: shell, patch, diff, git, deploy, "
    "config, cron, hook, gateway, secrets, credentials, memory or skill mutation. "
    "If the task requires the owner agent, return TASK_REQUIRES_OWNER_AGENT.",
)

BLOCK_TERMS = tuple(
    term.strip().lower()
    for term in os.environ.get(
        "LOCAL_AGENT_LANE_BLOCK_TERMS",
        "shell,terminal,command,bash,zsh,curl,rm ,patch,diff,apply_patch,heredoc,write_file,sed ,awk ,git,commit,push,reset,deploy,config,cron,scheduler,launchd,hook,webhook,gateway,memory,skill,credential,secret,token,api key",
    ).split(",")
    if term.strip()
)

TOOLS = [
    {
        "name": "local_support",
        "description": (
            "Ask a local model for low-risk support only: summary, classification, critique, draft, "
            "simple code explanation, and read-only long-context compression. Risky mutation prompts are blocked."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Task prompt for the local support model."},
                "max_tokens": {"type": "integer", "description": "Maximum output tokens, 1-2048.", "default": 512},
            },
            "required": ["prompt"],
            "additionalProperties": False,
        },
    },
    {
        "name": "local_support_health",
        "description": "Check whether the configured local model endpoint is reachable.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]


def boundary_blocked(prompt: str) -> bool:
    lower = prompt.lower()
    return any(term in lower for term in BLOCK_TERMS)


def call_local_model(prompt: str, max_tokens: int = 512) -> str:
    max_tokens = max(1, min(int(max_tokens), 2048))
    if boundary_blocked(prompt):
        return BOUNDARY_RESPONSE

    payload = {
        "model": LOCAL_MODEL_NAME,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": float(os.environ.get("LOCAL_AGENT_LANE_TEMPERATURE", "0.6")),
        "top_p": float(os.environ.get("LOCAL_AGENT_LANE_TOP_P", "0.95")),
    }
    req = urllib.request.Request(
        LOCAL_MODEL_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=float(os.environ.get("LOCAL_AGENT_LANE_TIMEOUT", "120"))) as resp:
        data = json.load(resp)
    return data["choices"][0]["message"]["content"].strip()


def health() -> str:
    try:
        answer = call_local_model("Reply with exactly: ONLINE", 20)
        if "ONLINE" in answer.upper():
            return "ONLINE"
        return f"REACHABLE_BUT_UNEXPECTED_RESPONSE: {answer[:160]}"
    except Exception as exc:  # noqa: BLE001 - surface concise health errors to MCP caller
        return f"OFFLINE: {type(exc).__name__}: {exc}"


def rpc_result(id_: Any, value: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": id_, "result": value}


def rpc_error(id_: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def tool_text(text: str, is_error: bool = False) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method")
    id_ = req.get("id")
    params = req.get("params") or {}

    if id_ is None and method and method.startswith("notifications/"):
        return None

    if method == "initialize":
        return rpc_result(
            id_,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )

    if method == "tools/list":
        return rpc_result(id_, {"tools": TOOLS})

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "local_support":
                prompt = str(args.get("prompt") or "").strip()
                if not prompt:
                    return rpc_result(id_, tool_text("missing prompt", True))
                return rpc_result(id_, tool_text(call_local_model(prompt, int(args.get("max_tokens") or 512))))
            if name == "local_support_health":
                status = health()
                return rpc_result(id_, tool_text(status, not status.startswith("ONLINE")))
            return rpc_result(id_, tool_text(f"unknown tool: {name}", True))
        except Exception as exc:  # noqa: BLE001
            return rpc_result(id_, tool_text(f"tool error: {type(exc).__name__}: {exc}", True))

    if method in {"resources/list", "prompts/list"}:
        return rpc_result(id_, {"resources" if method == "resources/list" else "prompts": []})

    return rpc_error(id_, -32601, f"method not found: {method}")


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            response = handle_request(json.loads(line))
        except Exception as exc:  # noqa: BLE001
            response = rpc_error(None, -32700, f"parse/handler error: {type(exc).__name__}: {exc}")
        if response is not None:
            print(json.dumps(response, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
