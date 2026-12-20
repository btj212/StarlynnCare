"""Clear a stale inspection summary after new citation text is stored.

A visit summarized before its citation text arrived can keep saying
"No citation text was included" after a loader writes
deficiencies.inspector_narrative. summarize_inspections.py only rewrites
rows whose narrative_summary is NULL, so those visits stay wrong until
the summary is blanked.

This helper blanks narrative_summary and narrative_summary_version only
when the loader actually added new non-empty citation text and the stored
summary is stale. An identical re-upsert leaves the summary alone.
The clear is compare-and-swap against the snapshotted summary, and a
successful clear also marks unpromoted drafts undone so --skip-drafted
can write a replacement.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

# Phrases from plain_visit_summaries.py and the Dec 19 Colorado stale rows,
# plus the missing-text wordings named in the invalidation rules.
STALE_PRE_CITATION_RE = re.compile(
    r"(?:"
    r"no citation text"
    r"|no deficiency text"
    r"|no report text"
    r"|no inspection text"
    r"|citation text was not"
    r"|citations were not included"
    r"|no narrative was"
    r"|not written out as a sentence"
    r"|does not include the regulation text"
    r"|does not include what the inspector found"
    r")",
    re.I,
)

SNAPSHOT_SQL = """
SELECT i.id::text,
       i.narrative_summary,
       COALESCE(
         (
           SELECT array_agg(d.inspector_narrative)
             FROM deficiencies d
            WHERE d.inspection_id = i.id
         ),
         ARRAY[]::text[]
       )
  FROM inspections i
 WHERE i.id = ANY(%s::uuid[])
"""

CLEAR_SQL = """
UPDATE inspections
   SET narrative_summary = NULL,
       narrative_summary_version = NULL
 WHERE id = %s::uuid
   AND narrative_summary IS NOT DISTINCT FROM %s
"""

UNDO_PENDING_DRAFTS_SQL = """
UPDATE inspection_summary_drafts
   SET undone_at = CURRENT_TIMESTAMP
 WHERE inspection_id = %s::uuid
   AND promoted_at IS NULL
   AND undone_at IS NULL
"""


def citation_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def citation_text_counts(values: Iterable[Any]) -> Counter[str]:
    counts: Counter[str] = Counter()
    for value in values:
        text = citation_text(value)
        if text:
            counts[text] += 1
    return counts


def nonempty_citation_texts(values: Iterable[Any]) -> frozenset[str]:
    return frozenset(citation_text_counts(values))


def added_citation_texts(previous: Iterable[Any], incoming: Iterable[Any]) -> frozenset[str]:
    """Non-empty inspector_narrative values whose stored count rose after the write."""
    before = citation_text_counts(previous)
    after = citation_text_counts(incoming)
    return frozenset(text for text, count in after.items() if count > before[text])


def is_stale_pre_citation_summary(summary: Any) -> bool:
    text = citation_text(summary)
    if not text:
        return False
    return STALE_PRE_CITATION_RE.search(text) is not None


def should_clear_stale_summary(
    narrative_summary: Any,
    previous_narratives: Iterable[Any],
    incoming_narratives: Iterable[Any],
) -> bool:
    """True only when new citation text landed on a stale stored summary.

    Idempotent re-runs that store the same inspector_narrative values return
    False, even if the summary still uses a pre-citation phrase.
    """
    if not citation_text(narrative_summary):
        return False
    added = added_citation_texts(previous_narratives, incoming_narratives)
    if not added:
        return False
    if is_stale_pre_citation_summary(narrative_summary):
        return True
    previous_cited = bool(nonempty_citation_texts(previous_narratives))
    incoming_cited = bool(nonempty_citation_texts(incoming_narratives))
    return (not previous_cited) and incoming_cited


def narratives_by_inspection(
    deficiency_rows: Iterable[Mapping[str, Any]],
) -> dict[str, list[Any]]:
    grouped: dict[str, list[Any]] = {}
    for row in deficiency_rows:
        inspection_id = str(row.get("inspection_id") or "")
        if not inspection_id:
            continue
        grouped.setdefault(inspection_id, []).append(row.get("inspector_narrative"))
    return grouped


def snapshot_citation_state(cur: Any, inspection_ids: Sequence[str]) -> dict[str, dict[str, Any]]:
    ids = [str(inspection_id) for inspection_id in inspection_ids if inspection_id]
    if not ids:
        return {}
    cur.execute(SNAPSHOT_SQL, (ids,))
    state: dict[str, dict[str, Any]] = {}
    for inspection_id, summary, narratives in cur.fetchall():
        state[str(inspection_id)] = {
            "narrative_summary": summary,
            "narratives": list(narratives or []),
        }
    return state


def inspection_ids_to_clear(
    previous_state: Mapping[str, Mapping[str, Any]],
    incoming_narratives: Mapping[str, Sequence[Any]],
) -> list[str]:
    cleared: list[str] = []
    for inspection_id, incoming in incoming_narratives.items():
        previous = previous_state.get(str(inspection_id)) or {}
        if should_clear_stale_summary(
            previous.get("narrative_summary"),
            previous.get("narratives") or [],
            incoming,
        ):
            cleared.append(str(inspection_id))
    return cleared


def clear_stale_summaries(
    cur: Any,
    *,
    previous_state: Mapping[str, Mapping[str, Any]],
    incoming_narratives: Mapping[str, Sequence[Any]],
    dry_run: bool = False,
) -> list[str]:
    """Blank stale summaries. Dry-run logs the count and writes nothing."""
    cleared = inspection_ids_to_clear(previous_state, incoming_narratives)
    if dry_run:
        print(
            f"Dry run: would clear {len(cleared)} stale inspection summaries",
            flush=True,
        )
        return cleared
    if cleared:
        actually_cleared: list[str] = []
        for inspection_id in cleared:
            expected = (previous_state.get(inspection_id) or {}).get("narrative_summary")
            cur.execute(CLEAR_SQL, (inspection_id, expected))
            updated = getattr(cur, "rowcount", 1)
            if updated:
                actually_cleared.append(inspection_id)
                cur.execute(UNDO_PENDING_DRAFTS_SQL, (inspection_id,))
        print(f"Cleared {len(actually_cleared)} stale inspection summaries", flush=True)
        return actually_cleared
    return cleared


def invalidate_after_deficiency_write(
    cur: Any,
    previous_state: Mapping[str, Mapping[str, Any]],
    *,
    incoming_narratives: Mapping[str, Sequence[Any]] | None = None,
    dry_run: bool = False,
) -> list[str]:
    """Compare the pre-write snapshot with the narratives now stored.

    Live writes re-read deficiencies so a loader does not have to rebuild
    the incoming text. Dry-run must pass the planned incoming narratives,
    because the database still holds the pre-write rows.
    """
    if incoming_narratives is None:
        if dry_run:
            raise ValueError("dry-run invalidation needs the planned incoming narratives")
        current = snapshot_citation_state(cur, list(previous_state))
        incoming_narratives = {
            inspection_id: current.get(inspection_id, {}).get("narratives") or []
            for inspection_id in previous_state
        }
        # Keep the pre-write summary: the post-write snapshot still has it.
        previous_state = {
            inspection_id: {
                "narrative_summary": previous_state[inspection_id].get("narrative_summary"),
                "narratives": previous_state[inspection_id].get("narratives") or [],
            }
            for inspection_id in previous_state
        }
    return clear_stale_summaries(
        cur,
        previous_state=previous_state,
        incoming_narratives=incoming_narratives,
        dry_run=dry_run,
    )
