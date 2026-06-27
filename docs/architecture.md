# Architecture

Hermes Local Agent Lanes is built around one rule:

> The frontier/cloud model owns decisions and side effects; local models provide bounded support context.

## Components

### 1. Owner agent

The owner agent is the only layer that may:

- modify files
- run shell commands
- apply patches
- change configuration
- commit/push
- deploy
- make final user-facing claims

In our production setup this is Hermes Agent using a high-capability model, but the pattern is not Hermes-specific.

### 2. Local support MCP server

`mcp_support_server.py` is a minimal stdio MCP server. It exposes two tools:

- `local_support`
- `local_support_health`

It wraps a local OpenAI-compatible `/v1/chat/completions` endpoint, usually backed by MLX, llama.cpp, Ollama, or another local runtime.

The MCP server is deliberately small and stateless. It does not read your repo, execute commands, or mutate files. It only forwards approved text prompts to the local model.

### 3. Boundary guard

Before the prompt reaches the local model, the server checks for mutation/execution terms such as:

- shell / terminal / command
- patch / diff / heredoc
- git / commit / push / reset
- deploy / config / cron / hook / gateway
- memory / skill
- credential / secret / token / API key

If any are detected, the tool returns:

```text
TASK_REQUIRES_OWNER_AGENT
```

This is intentionally conservative. False positives are acceptable; unsafe local execution is not.

### 4. SSH stdio mount

The safest remote pattern is:

```text
Remote MCP client → ssh user@host "python3 -m hermes_local_agent_lanes.mcp_support_server"
                 → local model endpoint on 127.0.0.1
```

This means the model server stays bound to localhost. SSH provides authentication and transport. No new LAN HTTP port is exposed.

### 5. Owner router

`owner_router.py` is a small callable demonstration of an owner-side router. It classifies requests into:

- `medium`
- `high`
- `xhigh`

and emits:

- mode: `plan`, `design`, or `execute`
- decision gates
- support packets for local models
- stop conditions

This is not meant to be a perfect classifier. It documents the contract between the owner and support lanes.

## Recommended loop-engineering flow

```text
1. Owner receives task
2. Owner classifies intensity and decision gates
3. Local support lane summarizes/reviews low-risk material
4. Owner designs or edits
5. Owner runs deterministic verification
6. Local support lane may summarize logs or critique the plan
7. Owner decides, commits, and reports
```

## Why not just let the local model edit?

Local models are getting fast enough to be excellent loop workers. They are not always reliable enough to own irreversible side effects. The useful middle ground is to let them increase iteration speed while the owner agent retains accountability.

## Public-safety notes

This repository intentionally excludes:

- model weights
- private workspace paths
- runtime databases
- conversation logs
- API keys or tokens
- vendor-specific billing details

Keep those out of public Git history.
