"""Record shapes and the database writer shared by every new-state loader.

A state module (``scrapers/states_online/<xx>.py``) turns the state's own pages
into ``Home`` records. This file is the only place those records become rows,
so each new state is a parser and nothing else.

Rules kept here:
  * Homes are always written unpublished, and an existing row's ``publishable``
    is never touched.
  * Every visit carries the state's own event id, so a second run updates the
    same row. Two visits on one day stay two visits.
  * ``None`` means the state did not say. It is never turned into zero, "no
    findings" or a severity.
"""

from __future__ import annotations

import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mc_signals import score_name


@dataclass
class Citation:
    code: str
    # Rule title or rule text, in the state's words. Never what the inspector found.
    description: str | None = None
    # What the inspector wrote. None when the state does not publish it.
    narrative: str | None = None
    # The state's own level ("Class II", "Type B"), exactly as printed.
    severity_raw: str | None = None
    # 1 to 4, 4 worst, only where the state publishes a level that maps to it.
    severity: int | None = None
    plan_of_correction: str | None = None
    corrected_date: date | None = None
    status: str | None = "cited"
    is_repeat: bool = False


@dataclass
class Visit:
    event_id: str  # unique inside the home
    visit_date: date
    visit_type: str  # the state's words
    is_complaint: bool
    source_url: str
    citations: list[Citation] = field(default_factory=list)
    # Citations the state says it issued. None when it does not say.
    citation_count: int | None = None
    narrative: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class Home:
    external_id: str
    name: str
    city: str
    source_url: str
    facility_type: str
    license_status: str  # LICENSED, PROBATION, PENDING, CLOSED or the state's word
    street: str | None = None
    zip: str | None = None
    county: str | None = None
    phone: str | None = None
    beds: int | None = None
    license_number: str | None = None
    license_type: str | None = None
    license_expiration: date | None = None
    operator_name: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    # The state's own memory care flag, and where it is printed.
    memory_care: bool = False
    memory_care_source: str | None = None
    visits: list[Visit] = field(default_factory=list)
    # True only when the home's whole visit list was read.
    visits_complete: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def facility_slug(name: str, external_id: str) -> str:
    """The state's id keeps two homes with one name apart."""
    base, suffix = slugify(name) or "facility", slugify(external_id)
    return base if base.endswith(f"-{suffix}") else f"{base}-{suffix}"


def problems(home: Home, today: date | None = None) -> list[str]:
    """Reasons this home must not be written. Empty when it is sound."""
    today = today or date.today()
    found: list[str] = []
    if not home.external_id.strip():
        found.append("no state id")
    if not home.name.strip():
        found.append("no name")
    if not slugify(home.city):
        found.append("no city")
    if home.beds is not None and not 0 < home.beds < 2000:
        found.append(f"bed count {home.beds}")
    ids = [visit.event_id for visit in home.visits]
    if len(ids) != len(set(ids)):
        found.append("two visits share an event id")
    for visit in home.visits:
        if not date(1990, 1, 1) <= visit.visit_date <= today:
            found.append(f"visit date {visit.visit_date}")
        if visit.citation_count is not None and visit.citation_count < len(visit.citations):
            found.append(f"visit {visit.event_id} lists more citations than its count")
        if any(not cite.code.strip() for cite in visit.citations):
            found.append(f"visit {visit.event_id} has a citation with no rule")
    return found


_FIND_SQL = "SELECT id::text FROM facilities WHERE state_code = %s AND external_id = %s"

_INSERT_SQL = """
INSERT INTO facilities (
    state_code, external_id, name, slug, city, city_slug, street, zip, county, phone, beds,
    license_number, license_type, license_status, license_expiration, facility_type,
    operator_name, latitude, longitude, source_url, care_category,
    serves_memory_care, publishable, mc_review_status,
    mc_signal_explicit_name, mc_signal_chain_name,
    memory_care_disclosure_filed, memory_care_disclosure_source, state_records_checked_at
) VALUES (
    %(state)s, %(external_id)s, %(name)s, %(slug)s, %(city)s, %(city_slug)s, %(street)s, %(zip)s,
    %(county)s, %(phone)s, %(beds)s, %(license_number)s, %(license_type)s, %(license_status)s,
    %(license_expiration)s, %(facility_type)s, %(operator_name)s, %(latitude)s, %(longitude)s,
    %(source_url)s, %(care_category)s, %(memory_care)s, false, 'needs_review',
    %(explicit_name)s, %(chain_name)s, %(memory_care)s, %(memory_care_source)s, %(checked_at)s
) RETURNING id::text
"""

# The name, slug and city stay as first stored, so a page address never moves on a reload.
_UPDATE_SQL = """
UPDATE facilities SET
    beds = COALESCE(%(beds)s, beds),
    street = COALESCE(%(street)s, street),
    zip = COALESCE(%(zip)s, zip),
    county = COALESCE(%(county)s, county),
    phone = COALESCE(%(phone)s, phone),
    license_number = COALESCE(%(license_number)s, license_number),
    license_type = %(license_type)s,
    license_status = %(license_status)s,
    license_expiration = COALESCE(%(license_expiration)s, license_expiration),
    operator_name = COALESCE(%(operator_name)s, operator_name),
    latitude = COALESCE(latitude, %(latitude)s),
    longitude = COALESCE(longitude, %(longitude)s),
    source_url = %(source_url)s,
    memory_care_disclosure_filed = %(memory_care)s,
    memory_care_disclosure_source = %(memory_care_source)s,
    state_records_checked_at = COALESCE(%(checked_at)s, state_records_checked_at),
    updated_at = now()
WHERE id = %(id)s
"""

_VISIT_SQL = """
INSERT INTO inspections (
    facility_id, inspection_date, inspection_type, is_complaint, total_deficiency_count,
    source_url, source_agency, source_event_id, scrape_run_id, raw_data
) VALUES (
    %(facility_id)s, %(date)s, %(type)s, %(is_complaint)s, %(count)s,
    %(source_url)s, %(agency)s, %(event_id)s, %(run_id)s, %(raw)s
)
ON CONFLICT (source_agency, source_event_id) WHERE source_event_id IS NOT NULL
DO UPDATE SET
    inspection_date = EXCLUDED.inspection_date,
    inspection_type = EXCLUDED.inspection_type,
    is_complaint = EXCLUDED.is_complaint,
    total_deficiency_count = EXCLUDED.total_deficiency_count,
    source_url = EXCLUDED.source_url,
    raw_data = COALESCE(inspections.raw_data, '{}'::jsonb) || EXCLUDED.raw_data
WHERE inspections.facility_id = EXCLUDED.facility_id
RETURNING id::text
"""

_CITATION_SQL = """
INSERT INTO deficiencies (
    inspection_id, code, description, inspector_narrative, severity, state_severity_raw,
    plan_of_correction, cited_date, corrected_date, status, is_repeat, immediate_jeopardy
) VALUES (
    %(inspection_id)s, %(code)s, %(description)s, %(narrative)s, %(severity)s, %(severity_raw)s,
    %(plan)s, %(cited)s, %(corrected)s, %(status)s, %(is_repeat)s, false
)
"""


def write_home(cur: Any, state: str, agency: str, run_id: str, home: Home, checked_at: Any) -> dict[str, int]:
    """Write one home with its visits and citations. The caller owns the transaction."""
    from psycopg.types.json import Jsonb

    signals = score_name(home.name)
    values = {
        **{key: getattr(home, key) for key in (
            "external_id", "name", "city", "street", "zip", "county", "phone", "beds",
            "license_number", "license_type", "license_status", "license_expiration",
            "facility_type", "operator_name", "latitude", "longitude", "source_url",
            "memory_care", "memory_care_source",
        )},
        "state": state,
        "slug": facility_slug(home.name, home.external_id),
        "city_slug": slugify(home.city),
        "care_category": "alf_memory_care" if home.memory_care else "alf_general",
        "explicit_name": signals.explicit_name,
        "chain_name": signals.chain_name,
        # A partly read home is not marked as checked, so the next run reads it again.
        "checked_at": checked_at if home.visits_complete else None,
    }
    cur.execute(_FIND_SQL, (state, home.external_id))
    found = cur.fetchone()
    if found:
        facility_id, new = found[0], 0
        cur.execute(_UPDATE_SQL, {**values, "id": facility_id})
    else:
        cur.execute(_INSERT_SQL, values)
        facility_id, new = cur.fetchone()[0], 1

    citations = 0
    for visit in home.visits:
        cur.execute(_VISIT_SQL, {
            "facility_id": facility_id,
            "date": visit.visit_date,
            "type": visit.visit_type,
            "is_complaint": visit.is_complaint,
            "count": visit.citation_count,
            "source_url": visit.source_url,
            "agency": agency,
            "event_id": f"{home.external_id}:{visit.event_id}",
            "run_id": run_id,
            "raw": Jsonb({**visit.raw, **({"narrative": visit.narrative} if visit.narrative else {})}),
        })
        row = cur.fetchone()
        if row is None:
            raise RuntimeError(f"visit {visit.event_id} is already stored under another home")
        cur.execute("DELETE FROM deficiencies WHERE inspection_id = %s", (row[0],))
        for cite in visit.citations:
            cur.execute(_CITATION_SQL, {
                "inspection_id": row[0],
                "code": cite.code,
                "description": cite.description,
                "narrative": cite.narrative,
                "severity": cite.severity,
                "severity_raw": cite.severity_raw,
                "plan": cite.plan_of_correction,
                "cited": visit.visit_date,
                "corrected": cite.corrected_date,
                "status": cite.status,
                "is_repeat": cite.is_repeat,
            })
            citations += 1
    return {"homes": 1, "new_homes": new, "visits": len(home.visits), "citations": citations}
