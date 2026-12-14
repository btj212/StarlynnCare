"""Pure duplicate checks for inspection loaders.

No database client and no network. The loader decides whether to call these
and passes rows it has already read. A miss inserts the visit. A hit skips
it. Storing an extra copy can be cleaned up later. Dropping a real visit
cannot.
"""

from __future__ import annotations

import re
from typing import Any

# A short shared phrase is not proof of a copy. Both sides must clear this
# length after letters and digits are kept and everything else is removed.
MIN_TEXT_CHARS = 200


def norm_text(s: str | None) -> str:
    """Lowercase and keep only a-z and 0-9, so spacing and punctuation do not split a copy."""
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


def _raw(row: dict[str, Any]) -> dict[str, Any]:
    raw = row.get("raw_data") or {}
    return raw if isinstance(raw, dict) else {}


def _report_index(row: dict[str, Any]) -> dict[str, Any]:
    meta = _raw(row).get("report_index_metadata") or {}
    return meta if isinstance(meta, dict) else {}


def _report_keys(row: dict[str, Any]) -> set[str]:
    keys = {
        row.get("source_event_id"),
        _raw(row).get("report_key"),
        _report_index(row).get("report_key"),
    }
    return {str(key).strip().lower() for key in keys if key}


def _new_findings(parsed: dict[str, Any]) -> list[tuple[str, str]]:
    return sorted(
        (
            (item.get("section") or "").strip().upper(),
            (item.get("class") or "").strip().upper(),
        )
        for item in parsed.get("deficiencies") or []
    )


def _stored_findings(row: dict[str, Any]) -> list[tuple[str, str]]:
    return sorted(
        (
            (item.get("code") or "").strip().upper(),
            (item.get("class") or "").strip().upper(),
        )
        for item in row.get("deficiencies") or []
    )


def ca_find_duplicate(
    parsed: dict[str, Any],
    existing_rows: list[dict[str, Any]],
) -> tuple[str, Any] | None:
    """Return (rule, stored id) when `parsed` is a copy of a row for this facility.

    Rules run in order. The first hit wins.
    R1: the CDSS report key is already stored. That key is the document's own id.
    R2: same date, type, and complaint number. This is the rule already on main.
    R3: same day, complaint numbers that do not conflict, the same long text,
    and the same finding set. The type may differ. Two different complaint
    numbers are two visits even when the text matches.
    """
    meta = parsed.get("report_index_metadata") or {}
    report_key = str((meta or {}).get("report_key") or "").strip().lower()
    inspection_date = parsed.get("inspection_date")
    inspection_type = (parsed.get("inspection_type") or "").strip().lower()
    complaint_id = parsed.get("complaint_id") or None
    text = norm_text(parsed.get("narrative_text"))

    for existing in existing_rows:
        if report_key and report_key in _report_keys(existing):
            return ("R1_report_key", existing["id"])

    for existing in existing_rows:
        same_type = (existing.get("inspection_type") or "").strip().lower() == inspection_type
        same_complaint = (existing.get("complaint_id") or None) == complaint_id
        if existing.get("inspection_date") == inspection_date and same_type and same_complaint:
            return ("R2_legacy_identity", existing["id"])

    new_findings = _new_findings(parsed)
    for existing in existing_rows:
        if existing.get("inspection_date") != inspection_date:
            continue
        stored_complaint = existing.get("complaint_id") or None
        if complaint_id and stored_complaint and complaint_id != stored_complaint:
            continue
        stored_text = norm_text(_raw(existing).get("narrative"))
        if len(text) < MIN_TEXT_CHARS or len(stored_text) < MIN_TEXT_CHARS or text != stored_text:
            continue
        if new_findings != _stored_findings(existing):
            continue
        return ("R3_same_day_same_text", existing["id"])
    return None
