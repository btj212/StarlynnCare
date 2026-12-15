"""One JSON record of a loader run. Pure Python: this module does not import a database driver.

The orchestrator runs ``fingerprint_sql`` itself. Tests only check that the
statement is a read.
"""

from __future__ import annotations

import json
import os
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

COUNTERS = ("read", "inserted", "updated", "unchanged", "skipped", "held", "errors")
STATUSES = ("ok", "partial", "failed")

# A drop larger than the smaller of these two fails the state.
ROW_DROP_FRACTION = 0.005
ROW_DROP_ROWS = 50

_SECRET_PARTS = ("KEY", "SECRET", "TOKEN", "PASSWORD", "URL")


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def resolve_git_sha() -> str:
    """GITHUB_SHA when Actions set it, otherwise ``git rev-parse``, otherwise unknown."""
    env_sha = os.environ.get("GITHUB_SHA", "").strip()
    if env_sha:
        return env_sha
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    sha = (result.stdout or "").strip()
    if result.returncode == 0 and sha:
        return sha
    return "unknown"


def _flag_is_secret(flag: str) -> bool:
    name = flag.split("=", 1)[0].upper()
    return any(part in name for part in _SECRET_PARTS)


def redact_argv(argv: list[str]) -> list[str]:
    """Replace the value after a flag whose name contains KEY, SECRET, TOKEN, PASSWORD, or URL."""
    redacted: list[str] = []
    skip_next = False
    for index, token in enumerate(argv):
        if skip_next:
            skip_next = False
            continue
        if token.startswith("-") and _flag_is_secret(token) and "=" in token:
            flag, _value = token.split("=", 1)
            redacted.append(f"{flag}=***")
            continue
        redacted.append(token)
        next_is_value = index + 1 < len(argv) and not argv[index + 1].startswith("-")
        if token.startswith("-") and _flag_is_secret(token) and next_is_value:
            redacted.append("***")
            skip_next = True
    return redacted


def fingerprint_sql(state: str) -> str:
    """Read-only counts and an inspection hash for one state.

    Every state predicate is a bound ``%s``. The hash concatenates id, date,
    and total_deficiency_count. It does not read narrative_summary_version.
    ``state`` is checked here so a caller cannot pass SQL text; the statement
    itself does not interpolate it.
    """
    code = (state or "").strip().upper()
    if len(code) != 2 or not code.isalpha():
        raise ValueError("state must be a two-letter code")
    return """
SELECT
  (SELECT count(*) FROM facilities WHERE state_code = %s) AS facilities,
  (SELECT count(*) FROM facilities WHERE state_code = %s AND publishable IS TRUE) AS publishable_facilities,
  (SELECT count(*)
     FROM inspections i
     JOIN facilities f ON f.id = i.facility_id
    WHERE f.state_code = %s) AS inspections,
  (SELECT count(*)
     FROM deficiencies d
     JOIN inspections i ON i.id = d.inspection_id
     JOIN facilities f ON f.id = i.facility_id
    WHERE f.state_code = %s) AS deficiencies,
  (SELECT count(*)
     FROM inspections i
     JOIN facilities f ON f.id = i.facility_id
    WHERE f.state_code = %s
      AND i.narrative_summary IS NULL) AS null_summaries,
  (SELECT count(*)
     FROM inspections i
     JOIN facilities f ON f.id = i.facility_id
    WHERE f.state_code = %s
      AND i.source_event_id IS NOT NULL) AS keyed_inspections,
  (SELECT count(*)
     FROM inspections i
     JOIN facilities f ON f.id = i.facility_id
    WHERE f.state_code = %s
      AND i.source_event_id IS NULL) AS unkeyed_inspections,
  (SELECT md5(string_agg(
            i.id::text || coalesce(i.inspection_date::text, '') || coalesce(i.total_deficiency_count, -1)::text,
            '' ORDER BY i.id))
     FROM inspections i
     JOIN facilities f ON f.id = i.facility_id
    WHERE f.state_code = %s) AS inspection_hash
""".strip()


def fingerprint_params(state: str) -> tuple[str, ...]:
    code = state.strip().upper()
    return (code,) * fingerprint_sql(code).count("%s")


def drop_exceeds(before: int, after: int) -> bool:
    """True when the count fell by more than 0.5 percent or 50 rows, whichever is smaller."""
    if after >= before:
        return False
    dropped = before - after
    limit = min(before * ROW_DROP_FRACTION, float(ROW_DROP_ROWS))
    return dropped > limit


def fingerprint_dropped(before: dict[str, Any] | None, after: dict[str, Any] | None) -> bool:
    if not before or not after:
        return False
    for key in ("inspections", "deficiencies"):
        if drop_exceeds(int(before.get(key) or 0), int(after.get(key) or 0)):
            return True
    return False


class RunManifest:
    def __init__(self, state: str, step: str, argv: list[str], git_sha: str | None = None) -> None:
        self.run_id = str(uuid.uuid4())
        self.state = state
        self.step = step
        self.git_sha = resolve_git_sha() if git_sha is None else git_sha
        self.argv = redact_argv(list(argv))
        self.started_at = utc_now()
        self.finished_at: str | None = None
        # None means the run did not measure that counter. A real zero is written
        # only by record(). An unmeasured counter must not look like "nothing changed".
        self.counters: dict[str, int | None] = {name: None for name in COUNTERS}
        self.sources: list[dict[str, Any]] = []
        self.steps: list[dict[str, Any]] = []
        self._current: dict[str, Any] | None = None
        self.before: dict[str, Any] | None = None
        self.after: dict[str, Any] | None = None
        self.status: str | None = None

    def begin_step(self, label: str, exit_code: int | None = None) -> None:
        step = {
            "label": label,
            "exit_code": exit_code,
            "counters": {name: None for name in COUNTERS},
            "sources": [],
        }
        self.steps.append(step)
        self._current = step

    @staticmethod
    def _add(bucket: dict[str, int | None], counter: str, n: int) -> None:
        current = bucket[counter]
        bucket[counter] = n if current is None else current + n

    def record(self, counter: str, n: int | None) -> None:
        """Add a measured count. None leaves the counter unmeasured."""
        if counter not in COUNTERS:
            raise ValueError(f"unknown counter {counter}")
        if n is None:
            return
        amount = int(n)
        self._add(self.counters, counter, amount)
        if self._current is not None:
            self._add(self._current["counters"], counter, amount)

    def add_source(self, url_or_file: str, sha256: str | None, nbytes: int | None) -> None:
        entry = {
            "url_or_file": url_or_file,
            "sha256": sha256 if sha256 else "unknown",
            "bytes": None if nbytes is None else int(nbytes),
        }
        self.sources.append(entry)
        if self._current is not None:
            self._current["sources"].append(dict(entry))

    def finish(self, status: str) -> None:
        if status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        self.status = status
        self.finished_at = utc_now()

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "state": self.state,
            "step": self.step,
            "git_sha": self.git_sha,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "argv": self.argv,
            "counters": self.counters,
            "sources": self.sources,
            "steps": self.steps,
            "before": self.before,
            "after": self.after,
            "status": self.status,
        }

    def summary_lines(self, path: Path | None = None) -> list[str]:
        counters = " ".join(
            f"{name}={'unknown' if self.counters[name] is None else self.counters[name]}"
            for name in COUNTERS
        )
        before_insp = (self.before or {}).get("inspections")
        after_insp = (self.after or {}).get("inspections")
        lines = [
            f"run_id: {self.run_id}",
            f"state: {self.state}",
            f"step: {self.step}",
            f"status: {self.status}",
            f"git_sha: {self.git_sha}",
            f"started_at: {self.started_at}",
            f"finished_at: {self.finished_at}",
            f"counters: {counters}",
            f"before_inspections: {before_insp} after_inspections: {after_insp}",
            f"manifest: {path if path is not None else ''}",
        ]
        if len(lines) != 10:
            raise RuntimeError(f"summary must be 10 lines, got {len(lines)}")
        return lines

    def write(self, path: Path | str) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return target
