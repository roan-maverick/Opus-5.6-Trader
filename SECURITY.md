# Security policy

## Reporting a vulnerability

Please do not open a public issue for security problems. Use GitHub's **Report a vulnerability** button on the Security tab of this repository (private vulnerability reporting). You will get a reply within 7 days.

## What is in scope

- `examples/webhook_receiver.py`: token checks, request size limits, file writes
- `examples/opus_agent.py`: handling of API keys and model replies
- Anything that could make a packet act as instructions to a model (prompt injection through packet fields such as `tag`)

## Keeping your setup safe

- **Always run the receiver with `--token`** and keep the token out of screenshots. TradingView sends it in the webhook URL.
- **Keep `ANTHROPIC_API_KEY` in your environment**, never in a file in this repository. `.gitignore` already excludes `.env`, `packets/` and `signals/`.
- **Packets are data, not instructions.** The agent prompt tells Claude Opus 5.6 so. Keep that rule if you write your own prompt.
- **Never give an agent broker or exchange credentials** through this project. It is built to produce analysis, not to trade.

## Supported versions

Only the latest commit on the default branch is supported.
