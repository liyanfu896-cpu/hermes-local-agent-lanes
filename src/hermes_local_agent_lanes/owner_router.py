from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from typing import Any

INTENSITY_LEVELS = ("medium", "high", "xhigh")
MODE_LEVELS = ("plan", "design", "execute")

XHIGH_TERMS = {
    "auth", "credential", "secret", "token", "billing", "cost", "paid", "security",
    "public", "publish", "reputation", "cron", "scheduler", "gateway", "plugin",
    "hook", "memory", "skill", "deploy", "release", "production", "mcp", "agent routing",
}
HIGH_TERMS = {
    "implement", "debug", "refactor", "test", "benchmark", "architecture", "review",
    "multi-file", "repo", "commit", "integration", "build", "bug",
}
MUTATION_TERMS = {
    "edit", "write", "patch", "commit", "push", "deploy", "create", "update", "remove",
    "delete", "fix", "implement", "wire", "configure",
}


@dataclass
class Route:
    intensity: str
    mode: str
    reason: list[str]
    decision_gates: list[str]
    owner_role: str
    local_support_allowed: list[str]
    support_packets: list[dict[str, Any]]
    stop_conditions: list[str]


def contains_any(text: str, terms: set[str]) -> list[str]:
    lower = text.lower()
    return sorted(t for t in terms if t in lower)


def decision_gates_for(text: str) -> list[str]:
    lower = text.lower()
    gates = []
    if any(t in lower for t in ["paid", "cost", "billing", "money", "api key"]):
        gates.append("money")
    if any(t in lower for t in ["public", "publish", "tweet", "post", "star", "reputation"]):
        gates.append("reputation")
    if any(t in lower for t in ["secret", "credential", "token", "auth", "security"]):
        gates.append("security")
    if any(t in lower for t in ["strategy", "direction", "decide", "policy", "architecture", "design"]):
        gates.append("direction")
    return gates


def route_request(request: str, include_packets: bool = True) -> Route:
    xhits = contains_any(request, XHIGH_TERMS)
    hhits = contains_any(request, HIGH_TERMS)
    mhits = contains_any(request, MUTATION_TERMS)

    if xhits:
        intensity = "xhigh"
        reason = [f"xhigh terms: {', '.join(xhits[:8])}"]
    elif hhits:
        intensity = "high"
        reason = [f"high terms: {', '.join(hhits[:8])}"]
    else:
        intensity = "medium"
        reason = ["bounded low-risk request"]

    if mhits:
        mode = "execute"
    elif any(t in request.lower() for t in ["design", "architecture", "plan", "strategy"]):
        mode = "design"
    else:
        mode = "plan"

    gates = decision_gates_for(request)
    allowed = ["summary", "classification", "critique", "draft", "checklist"]
    packets: list[dict[str, Any]] = []
    if include_packets:
        packets = [
            {"task": "summary", "prompt": "Summarize the request into owner-agent context. Do not propose commands."},
            {"task": "classify", "prompt": "Classify risk boundaries: money/reputation/security/direction/none."},
            {"task": "critique", "prompt": "List hidden risks and missing verification. Do not propose mutations."},
        ]

    return Route(
        intensity=intensity,
        mode=mode,
        reason=reason,
        decision_gates=gates,
        owner_role="owner executes, verifies, commits, reports; local models are advisory-only",
        local_support_allowed=allowed,
        support_packets=packets,
        stop_conditions=[
            "money/reputation/security/direction decision needs the human owner",
            "local support output asks to execute or mutate files",
            "verification cannot be made deterministic",
        ],
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Demo owner-router for local support lanes")
    parser.add_argument("request", nargs="?", default="")
    parser.add_argument("--no-packets", action="store_true")
    args = parser.parse_args(argv)
    route = route_request(args.request, include_packets=not args.no_packets)
    print(json.dumps(asdict(route), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
