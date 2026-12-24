#!/usr/bin/env python3
"""
Send Claude Opus 5.6 Indicator packets to Claude Opus 5.6 and save its signals.

Reads a claude-opus-5.6/v1 packet (from webhook_receiver.py), sends it to Claude Opus 5.6
through the Anthropic Messages API with the system prompt in agent/OPUS_PROMPT.md and the
JSON output schema in agent/opus-signal.schema.json (structured outputs), and saves the reply:

    signals/latest.json          newest signal
    signals/history.jsonl        every signal, one per line

Standard library only. No installs. Needs ANTHROPIC_API_KEY in the environment.

Usage:
    # one packet
    python3 examples/opus_agent.py --packet packets/latest.json

    # follow packets/history.jsonl and answer every new packet (Ctrl+C to stop)
    python3 examples/opus_agent.py --watch

    # only setups and trade updates, skip plain BAR_CLOSE packets
    python3 examples/opus_agent.py --watch --events-only

    # print the request without calling the API
    python3 examples/opus_agent.py --packet examples/sample_packet.json --dry-run

This script never places orders. It writes analysis to disk. You decide.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPT_FILE = ROOT / "agent" / "OPUS_PROMPT.md"
SCHEMA_FILE = ROOT / "agent" / "opus-signal.schema.json"
PACKET_SCHEMA = "claude-opus-5.6/v1"
DEFAULT_MODEL = "claude-opus-5-6"
API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2026-10-21"
MAX_TOKENS = 16000


def load_instructions(path: Path = PROMPT_FILE) -> str:
    """Return the first fenced code block of OPUS_PROMPT.md: the system prompt itself."""
    text = path.read_text(encoding="utf-8")
    match = re.search(r"```[a-z]*\n(.*?)\n```", text, re.S)
    if not match:
        raise ValueError(f"no prompt block found in {path}")
    return match.group(1).strip()


def load_output_schema(path: Path = SCHEMA_FILE) -> dict:
    """Load the opus-signal schema and drop the keywords structured outputs do not need."""
    schema = json.loads(path.read_text(encoding="utf-8"))
    for key in ("$schema", "$id", "title"):
        schema.pop(key, None)
    return schema


def build_request(packet: dict, model: str, effort: str | None = None) -> dict:
    """Build the Messages API body for one packet."""
    output_config = {"format": {"type": "json_schema", "schema": load_output_schema()}}
    if effort:
        output_config["effort"] = effort
    return {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "system": load_instructions(),
        "messages": [
            {"role": "user", "content": "Packet:\n" + json.dumps(packet, separators=(",", ":"))}
        ],
        "output_config": output_config,
    }


def extract_text(response: dict) -> str:
    """Pull the model's text out of a Messages API reply (thinking blocks are skipped)."""
    stop = response.get("stop_reason")
    if stop == "refusal":
        raise RuntimeError("model refused this packet")
    if stop == "max_tokens":
        raise RuntimeError("reply was cut off at max_tokens; raise MAX_TOKENS or lower --effort")
    parts = [b.get("text", "") for b in response.get("content", []) if b.get("type") == "text"]
    if not parts:
        raise RuntimeError("no text in the response")
    return "".join(parts)


def call_opus(body: dict, api_key: str, timeout: int = 600) -> dict:
    """POST the request and return the parsed signal."""
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode(),
        headers={
            "x-api-key": api_key,
            "anthropic-version": API_VERSION,
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            response = json.loads(resp.read())
    except urllib.error.HTTPError as err:
        detail = err.read().decode(errors="replace")[:500]
        raise RuntimeError(f"API error {err.code}: {detail}") from None
    return json.loads(extract_text(response))


def save_signal(out_dir: Path, signal: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "latest.json").write_text(json.dumps(signal, indent=2))
    with (out_dir / "history.jsonl").open("a") as f:
        f.write(json.dumps(signal, separators=(",", ":")) + "\n")


def summary(signal: dict) -> str:
    head = f"{signal.get('symbol')} {signal.get('timeframe')}  {signal.get('decision')} ({signal.get('confidence')})"
    if signal.get("entry") is not None:
        head += f"  entry {signal['entry']}  stop {signal.get('stop')}  T1 {signal.get('target_1')}  T2 {signal.get('target_2')}"
    return head + "\n    " + str(signal.get("candle_read", ""))


def handle(packet: dict, args: argparse.Namespace, api_key: str) -> None:
    if packet.get("schema") != PACKET_SCHEMA:
        print(f"skipped: schema is {packet.get('schema')!r}, expected {PACKET_SCHEMA}")
        return
    if args.events_only and packet.get("event") == "BAR_CLOSE":
        return
    body = build_request(packet, args.model, args.effort)
    if args.dry_run:
        print(json.dumps(body, indent=2))
        return
    signal = call_opus(body, api_key)
    save_signal(Path(args.out), signal)
    print(summary(signal))


def watch(args: argparse.Namespace, api_key: str) -> None:
    history = Path(args.history)
    print(f"Watching {history} for new packets (model {args.model}). Ctrl+C to stop.")
    offset = history.stat().st_size if history.exists() else 0
    while True:
        if history.exists() and history.stat().st_size > offset:
            with history.open() as f:
                f.seek(offset)
                lines = f.readlines()
                offset = f.tell()
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                try:
                    handle(json.loads(line), args, api_key)
                except Exception as err:  # keep watching after one bad packet or API error
                    print(f"error: {err}", file=sys.stderr)
        time.sleep(args.interval)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask Claude Opus 5.6 for a signal on Claude Opus 5.6 Indicator packets.")
    parser.add_argument("--packet", default="packets/latest.json", help="packet file to analyse")
    parser.add_argument("--watch", action="store_true", help="follow --history and analyse every new packet")
    parser.add_argument("--history", default="packets/history.jsonl")
    parser.add_argument("--events-only", action="store_true", help="skip BAR_CLOSE packets")
    parser.add_argument("--model", default=os.environ.get("OPUS_MODEL", DEFAULT_MODEL))
    parser.add_argument("--effort", default=None, help="optional effort: low, medium, high, xhigh or max (default: model default)")
    parser.add_argument("--out", default="signals", help="folder where signals are saved")
    parser.add_argument("--interval", type=float, default=2.0, help="seconds between checks in --watch mode")
    parser.add_argument("--dry-run", action="store_true", help="print the request instead of calling the API")
    args = parser.parse_args()

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key and not args.dry_run:
        sys.exit("Set ANTHROPIC_API_KEY first (or use --dry-run).")

    if args.watch:
        try:
            watch(args, api_key)
        except KeyboardInterrupt:
            print("\nstopped")
        return
    handle(json.loads(Path(args.packet).read_text()), args, api_key)


if __name__ == "__main__":
    main()
