"""Titles and descriptions must not state a rank, a share of peers, or a letter.

"Frankfort" and "frank" stay allowed: the check uses a word boundary.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from validate.meta_check import unsupported_claim  # noqa: E402


def main() -> int:
    failures: list[str] = []

    def expect(text: str, token: str | None) -> None:
        got = unsupported_claim(text)
        if got != token:
            failures.append(f"{text!r}: expected {token!r}, got {got!r}")

    expect("Top 19% of homes in the county", "top N%")
    expect("ranked in the bottom 4%", "bottom N%")
    expect("Sits at the 75th percentile of peers", "percentile")
    expect("This home is ranked #3", "rank")
    expect("This home is ranked #3, not #4", "rank")
    expect("The ranking is not published", None)
    expect("We do not publish a ranking", None)
    expect("Grade B on the inspection file", "letter grade")
    expect("a B+ grade on the inspection file", "letter grade")
    expect("Frankfort Assisted Living", None)
    expect("A frank note about the visit", None)
    expect("Harbor House, CA | State inspection records", None)
    expect("22 citations, inspected Jul 2026", None)

    if failures:
        print("\n".join(failures))
        return 1
    print("meta claim checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
