# Local Agent Lanes

```text
Cloud owner agent
  |
  | MCP tool call: local_support(prompt)
  v
stdio MCP server
  |
  | hard boundary guard
  |   - block shell/patch/git/config/cron/hook/secrets
  v
local OpenAI-compatible model endpoint
  |
  | summary / classify / critique / draft
  v
Owner agent re-checks, executes, verifies, reports
```

## Remote mount

```text
Other computer MCP client
  |
  | ssh user@workstation "python3 -m hermes_local_agent_lanes.mcp_support_server"
  v
Workstation local support lane
  |
  | localhost only
  v
MLX / llama.cpp / Ollama model server
```
