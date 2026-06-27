# Security Policy

This project is a safety pattern, not a sandbox.

## Supported use

Use the MCP support server for low-risk text support only:

- summarization
- classification
- critique
- drafting
- simple code explanation
- read-only context compression

## Not supported

Do not use local support lanes for:

- shell command execution
- patch/diff generation that is applied blindly
- git operations
- deployment
- configuration changes
- cron/scheduler/hook/gateway mutation
- secrets handling
- final user-facing quality control

## Recommended deployment

Prefer SSH stdio mounting from remote computers. Keep the local model HTTP endpoint bound to `127.0.0.1` unless you have a separate authenticated reverse proxy and understand the risk.

## Reporting issues

Open a GitHub issue for bugs or safety concerns. Do not include secrets, private logs, or proprietary code in public issues.
