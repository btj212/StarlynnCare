"""Row identity for a repeated Washington WAC heading.

The first printed heading of a code keeps whatever id the original load
stored. A later heading of that same code, with its own finding, is
ordinal 2, 3, ... and its id is uuid5 of the name below. Nothing here
reads or writes the database.
"""

from __future__ import annotations

import uuid

NAMESPACE = uuid.UUID("6f1d3c2a-9b7e-4c55-8a10-20261213a0f1")


def row_key_name(inspection_id: str, code_label: str, ordinal: int) -> str:
    """wa332:<inspection_id>:<code> for the first heading, then :2, :3, ..."""
    if ordinal < 1:
        raise ValueError(f"ordinal must be >= 1, got {ordinal}")
    if ordinal == 1:
        return f"wa332:{inspection_id}:{code_label}"
    return f"wa332:{inspection_id}:{code_label}:{ordinal}"


def row_id(inspection_id: str, code_label: str, ordinal: int) -> str:
    return str(uuid.uuid5(NAMESPACE, row_key_name(inspection_id, code_label, ordinal)))


def missing_ordinals(existing_count: int, wanted: int) -> range:
    """Ordinals to insert. Empty when the stored rows already cover wanted."""
    return range(existing_count + 1, wanted + 1)


def plan_inserts(
    inspection_id: str,
    rows: list[tuple[str, str, int]] | tuple[tuple[str, str, int], ...],
    existing_counts: dict[str, int],
) -> list[dict[str, str | int]]:
    """Rows whose ordinal is above the number already stored for that code.

    rows is the parsed list of (code label, title, ordinal) in print order.
    existing_counts maps a code label to how many deficiency rows are stored.
    A second call, after those counts include the rows just inserted, is empty.
    """
    wanted: dict[str, int] = {}
    for code, _title, ordinal in rows:
        if ordinal > wanted.get(code, 0):
            wanted[code] = ordinal
    planned: list[dict[str, str | int]] = []
    seen: set[tuple[str, int]] = set()
    for code, title, ordinal in rows:
        if (code, ordinal) in seen:
            continue
        existing = existing_counts.get(code, 0)
        if ordinal not in missing_ordinals(existing, wanted.get(code, 0)):
            continue
        seen.add((code, ordinal))
        planned.append(
            {
                "id": row_id(inspection_id, code, ordinal),
                "code": code,
                "description": title,
                "ordinal": ordinal,
            }
        )
    return planned
