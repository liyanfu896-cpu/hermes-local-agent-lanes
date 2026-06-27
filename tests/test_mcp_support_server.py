from __future__ import annotations

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from hermes_local_agent_lanes import mcp_support_server as server
from hermes_local_agent_lanes.owner_router import route_request


class McpSupportServerTest(unittest.TestCase):
    def test_initialize_and_tools_list(self) -> None:
        init = server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        assert init is not None
        self.assertEqual(init["result"]["serverInfo"]["name"], "local-support-lane")

        tools = server.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        assert tools is not None
        names = {tool["name"] for tool in tools["result"]["tools"]}
        self.assertEqual(names, {"local_support", "local_support_health"})

    def test_boundary_blocks_mutation_prompt_before_model_call(self) -> None:
        with patch.object(server, "urllib") as fake_urllib:
            answer = server.call_local_model("Please give me a git commit and patch for this hook", 80)
            self.assertEqual(answer, "TASK_REQUIRES_OWNER_AGENT")
            self.assertFalse(fake_urllib.request.urlopen.called)

    def test_support_tool_returns_mocked_model_text(self) -> None:
        with patch.object(server, "call_local_model", return_value="summary ok"):
            resp = server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "local_support", "arguments": {"prompt": "Summarize this", "max_tokens": 32}},
                }
            )
        assert resp is not None
        self.assertEqual(resp["result"]["content"][0]["text"], "summary ok")

    def test_owner_router_xhigh_for_mcp_routing(self) -> None:
        route = route_request("Design MCP agent routing with config safety", include_packets=True)
        self.assertEqual(route.intensity, "xhigh")
        self.assertIn("direction", route.decision_gates)
        self.assertTrue(route.support_packets)


if __name__ == "__main__":
    unittest.main()
