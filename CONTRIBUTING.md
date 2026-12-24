# Contributing

Thanks for helping make the Claude Opus 5.6 Indicator better. Bug reports, new packet fields and agent workflows are all welcome. Keep the chart clean: new detail belongs in the packet, not on the candles.

## Ground rules

1. **No repainting.** Signals, trade tracking, the record and packets run on closed candles (`barstate.isconfirmed`). Higher-timeframe values use `expr[1]` with `lookahead = barmerge.lookahead_on`.
2. **Every number is in the packet.** If the dashboard shows something a model would need, the packet carries it too.
3. **Schema changes are explicit.** A new or renamed field updates `docs/PACKET_SCHEMA.md`, `examples/sample_packet.json` and, for breaking changes, the schema version (`claude-opus-5.6/v2`).
4. **Keep packets compact.** The sample packet must stay under 4,096 characters on one line.
5. **No order execution.** This project produces data and analysis. Pull requests that place, modify or cancel orders will not be merged.

## Workflow

```bash
git clone https://github.com/roan-maverick/TradingView-Indicator-For-Opus-5.6
cd TradingView-Indicator-For-Opus-5.6
python3 -m unittest discover -s tests -v   # standard library only
```

Before opening a pull request:

- Paste `claude-opus-5.6-indicator.pine` into the TradingView Pine Editor and confirm it compiles with no errors.
- Run the tests above. CI runs them on Python 3.10 and 3.12.
- Describe what changed on the chart and in the packet. A screenshot helps.

## Style

- Pine Script v6, 4-space indentation, inputs grouped like the existing `G_*` groups.
- Plain, short labels on the chart. Enum values in packets are `UPPER_SNAKE_CASE`.
- Python examples use the standard library only.
