#!/usr/bin/env python3
"""Save a few pages of a state source so a parser can be written from real HTML.

Reads scrapers/fixtures/source_samples.json: {"XX": ["https://...", ...]}.
No database, no secrets.

    python3 scrapers/source_sample.py --state VA --out /tmp/samples
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from state_source import SourceBlocked, SourceError, StateSource

SAMPLES = Path(__file__).resolve().parent / "fixtures" / "source_samples.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    urls = json.loads(SAMPLES.read_text()).get(args.state, [])
    source = StateSource()
    args.out.mkdir(parents=True, exist_ok=True)
    blocked = False
    for number, url in enumerate(urls, start=1):
        try:
            body = source.fetch(url)
        except SourceBlocked as exc:
            print(f"{number:02d} BLOCKED {exc}")
            blocked = True
            break
        except SourceError as exc:
            print(f"{number:02d} ERROR {exc}")
            continue
        (args.out / f"{number:02d}.bin").write_bytes(body)
        print(f"{number:02d} {len(body)} bytes {url}")
    for origin, rules in source._rules.items():
        print(f"robots {origin}: {rules}")
    return 1 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
