"""Family-alert decisions that do not send mail or open a database connection.

California mail stays off unless ``CA_ALERTS_SEND`` is ``1``. A Loops 401 is a
failed ledger entry, never a sent one. Unsent notes older than seven days expire.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from _run_manifest import RunManifest

ALERT_MAX_AGE = timedelta(days=7)
_STATES_WITHOUT_CITATION_CLAUSE = frozenset({"OR", "OREGON", "TX", "TEXAS"})
_CITATION_TOKEN = (
    r"\+\d+\s+citations|-\d+\s+citations|(?<!\d)0\s+citations|no new citations|no citations"
)
_CITATION_IN_TEXT = re.compile(
    rf",\s*(?:{_CITATION_TOKEN})|(?:{_CITATION_TOKEN})\s*,\s*|(?:{_CITATION_TOKEN})",
    re.IGNORECASE,
)
_CITATION_PHRASE = re.compile(_CITATION_TOKEN, re.IGNORECASE)
_POSITIVE_CITATION = re.compile(r"\+(\d+)\s+citations\Z", re.IGNORECASE)


def redact_email(email: str) -> str:
    """Keep the domain and the first letter. The rest of the local part stays out of logs."""
    text = str(email or "").strip()
    local, sep, domain = text.partition("@")
    if not sep or not local or not domain:
        return "***"
    return f"{local[0]}***@{domain}"


def public_loops_failure(status_code: int, body: str) -> str:
    """A stderr line a person can read. It never includes a key or a token."""
    cleaned = " ".join((body or "").split())[:120]
    lowered = cleaned.lower()
    if "bearer " in lowered or "api_key" in lowered or "secret" in lowered:
        cleaned = ""
    if status_code:
        return f"Loops {status_code} {cleaned}".strip()
    return cleaned or "send failed"


class LoopsHTTPError(RuntimeError):
    def __init__(self, status_code: int, body: str) -> None:
        self.status_code = status_code
        self.body = (body or "")[:300]
        super().__init__(public_loops_failure(status_code, self.body))


def _known_count(payload: dict[str, Any] | None, key: str) -> int | None:
    if not isinstance(payload, dict) or key not in payload:
        return None
    value = payload[key]
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        return int(value.strip())
    return None


def citation_clause_omitted(state_code: str | None) -> bool:
    """Oregon, Texas, and an unknown state never carry a citation count.

    A blank state is unknown. Doubt leaves the clause off.
    """
    state = str(state_code or "").strip().upper()
    if not state:
        return True
    return state in _STATES_WITHOUT_CITATION_CLAUSE


def _positive_citation(phrase: str) -> bool:
    match = _POSITIVE_CITATION.fullmatch(phrase.strip())
    return match is not None and int(match.group(1)) > 0


def _tidy_summary(text: str) -> str:
    cleaned = re.sub(r"\(\s*,\s*", "(", text)
    cleaned = re.sub(r",\s*\)", ")", cleaned)
    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+\)", ")", cleaned)
    cleaned = re.sub(r"\(\s+", "(", cleaned)
    return cleaned.strip()


def _strip_citation_clauses(text: str, *, omit_all: bool) -> str:
    def replace(match: re.Match[str]) -> str:
        token = _CITATION_PHRASE.search(match.group(0))
        phrase = token.group(0) if token else match.group(0)
        if not omit_all and _positive_citation(phrase):
            return match.group(0)
        return ""

    return _tidy_summary(_CITATION_IN_TEXT.sub(replace, text))


def _as_payload(value: object) -> dict[str, Any] | None:
    if isinstance(value, dict):
        return value
    return None


def _citation_from_counts(
    before: object,
    after: object,
    state_code: str | None,
) -> str | None:
    """A positive citation change, or nothing. The state is the caller's, not the text."""
    before_payload = _as_payload(before)
    after_payload = _as_payload(after)
    if citation_clause_omitted(state_code):
        return None
    if after_payload is None:
        return None
    if after_payload.get("citations_loaded") is False:
        return None
    for side in (before_payload, after_payload):
        if side is not None and "stored_cited_count" in side and side.get("stored_cited_count") is None:
            return None
    before_count = _known_count(before_payload, "deficiency_count")
    after_count = _known_count(after_payload, "deficiency_count")
    if before_count is None or after_count is None:
        return None
    delta = after_count - before_count
    if delta <= 0:
        return None
    return f"+{delta} citations"


def _insert_citation(text: str, clause: str) -> str:
    if "(" in text and ")" in text:
        close = text.rfind(")")
        open_at = text.rfind("(", 0, close)
        inner = text[open_at + 1:close].strip()
        if inner:
            return _tidy_summary(f"{text[:close].rstrip()}, {clause}{text[close:]}")
        return _tidy_summary(f"{text[:open_at]}({clause}){text[close + 1:]}")
    return _tidy_summary(f"{text} ({clause})")


def prepare_family_summary(
    saved: str,
    *,
    state_code: str | None,
    before: object = None,
    after: object = None,
) -> str:
    """Wording that is safe to mail.

    When the saved before and after counts are present, the citation clause is
    rebuilt from those counts and from the scan or facility state. The saved
    sentence is not trusted for the count or the state. Without counts, zero
    citation phrases are removed, and the whole citation clause is removed for
    Oregon, Texas, and an unknown state.
    """
    text = str(saved or "")
    before_payload = _as_payload(before)
    after_payload = _as_payload(after)
    have_counts = (
        _known_count(before_payload, "deficiency_count") is not None
        and _known_count(after_payload, "deficiency_count") is not None
    )
    if have_counts:
        clause = _citation_from_counts(before_payload, after_payload, state_code)
        scrubbed = _strip_citation_clauses(text, omit_all=True)
        if clause:
            return _insert_citation(scrubbed, clause)
        return scrubbed
    return _strip_citation_clauses(text, omit_all=citation_clause_omitted(state_code))


def ca_alerts_send_enabled() -> bool:
    """California family mail is paused unless this is exactly ``1``."""
    return os.environ.get("CA_ALERTS_SEND", "0").strip() == "1"


def alert_is_expired(started_at: datetime, now: datetime) -> bool:
    """True when an unsent note is older than seven days."""
    started = started_at
    current = now
    if started.tzinfo is None and current.tzinfo is not None:
        started = started.replace(tzinfo=current.tzinfo)
    if current.tzinfo is None and started.tzinfo is not None:
        current = current.replace(tzinfo=started.tzinfo)
    return current - started > ALERT_MAX_AGE


def partition_by_age(
    scans: list[dict[str, Any]],
    now: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split scans into ones still inside seven days and ones to drop."""
    fresh: list[dict[str, Any]] = []
    expired: list[dict[str, Any]] = []
    for scan in scans:
        started = scan.get("started_at")
        if isinstance(started, datetime) and alert_is_expired(started, now):
            expired.append(scan)
        else:
            fresh.append(scan)
    return fresh, expired


def deliver_alert(
    *,
    state_code: str,
    payload: dict[str, Any],
    client: Any,
    ledger: list[dict[str, Any]],
) -> str:
    """Send, hold, or record a failure. Never marks a hold or a failure as sent."""
    if state_code == "CA" and not ca_alerts_send_enabled():
        summary = str((payload.get("data_variables") or {}).get("summary") or "")
        print(f"would send to {redact_email(str(payload.get('to') or ''))}: {summary}")
        ledger.append(
            {
                "action": "would-send",
                "payload": payload,
                "counted_as_sent": False,
            }
        )
        return "held"
    try:
        client.send(payload)
    except LoopsHTTPError as exc:
        ledger.append(
            {
                "action": "failed",
                "status_code": exc.status_code,
                "error": str(exc),
                "counted_as_sent": False,
            }
        )
        return "failed"
    except Exception as exc:  # noqa: BLE001
        ledger.append(
            {
                "action": "failed",
                "status_code": 0,
                "error": str(exc),
                "counted_as_sent": False,
            }
        )
        return "failed"
    return "sent"


def alert_exit_code(ledger: list[dict[str, Any]]) -> int:
    """A recorded send failure fails the process. Holds and expirations do not."""
    if any(item.get("action") == "failed" for item in ledger):
        return 1
    return 0


def flush_alert_ledger(
    directory: Path | str,
    state: str,
    ledger: list[dict[str, Any]],
    *,
    paused: bool = False,
) -> Path:
    """Write the would-send list, or a Loops failure, into the run manifest."""
    manifest = RunManifest(state, "watch_alerts", ["watch_alerts"])
    manifest.begin_step("watch_alerts", 1 if alert_exit_code(ledger) else 0)
    failed = [item for item in ledger if item.get("action") == "failed"]
    if failed:
        manifest.record("errors", len(failed))
    held = [item for item in ledger if item.get("action") == "would-send"]
    if held:
        manifest.record("skipped", len(held))
    wrote_source = False
    for item in ledger:
        action = item.get("action")
        if action == "would-send":
            payload = item.get("payload") or {}
            summary = str((payload.get("data_variables") or {}).get("summary") or "")
            manifest.add_source(
                f"would-send:{redact_email(str(payload.get('to') or ''))}:{summary}",
                None,
                None,
            )
            wrote_source = True
        elif action == "failed":
            manifest.add_source(f"loops-failed:{item.get('status_code')}", None, None)
            wrote_source = True
        elif action == "expired":
            manifest.add_source("expired", None, None)
            wrote_source = True
    if paused and not wrote_source:
        manifest.add_source("would-send:none", None, None)
    manifest.finish("failed" if failed else "ok")
    path = Path(directory) / f"{manifest.run_id}.json"
    return manifest.write(path)
