# Changelog

## 1.0.3 · 2026-12-24

- Maintenance release.

## 1.0.2 · 2026-12-24

- Maintenance release.

## 1.0.1 · 2026-12-24

- Maintenance release.

## 1.0.0 · 2026-12-24

- First release of the Claude Opus 5.6 Indicator: the AI Agent Lens engine, line for line, built for Claude Opus 5.6.
- One JSON packet per closed candle (`claude-opus-5.6/v1`), five-factor long and short scores, ATR risk map, Opus Readout panel.
- `CLAUDE.md` so Claude Code finds the packets and the prompt on its own.
- `examples/opus_agent.py` sends packets to `claude-opus-5-6` through the Anthropic Messages API with a JSON output schema. Standard library only.
