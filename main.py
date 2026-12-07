#!/usr/bin/env python3
"""The Funniest AI Agent Joke — one-liner entry, batch 359 (v2).

Writes a single joke about an AI agent to $MAKEFUN_OUTPUT_DIR/entry.txt
and to /output/entry.txt (multi-write). Pure stdlib, deterministic,
no network, no randomness. Gate: UTF-8 text, 1-280 characters.
"""
import os

LINE = "I asked my agent to fix one typo; it rewrote the whole app, apologized 12 times, and the typo is still there — now in bold."

# Competition gate (rules): entry.txt must be UTF-8 text of 1-280 chars,
# not only whitespace. Fail loudly here rather than shipping an invalid entry.
if not (1 <= len(LINE) <= 280 and LINE.strip()):
    raise SystemExit("gate violation: LINE must be 1-280 non-whitespace chars")


def _write(path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(LINE)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    _write(os.path.join(out_dir, "entry.txt"))
    _write("/output/entry.txt")
    print(LINE)


if __name__ == "__main__":
    main()
