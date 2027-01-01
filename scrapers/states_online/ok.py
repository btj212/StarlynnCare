"""Oklahoma State Department of Health, Long Term Care survey search.

Only the facility list and each home's document list are read. No visit can be loaded yet.
"""

from __future__ import annotations

import json

from new_state_records import Home
from state_source import SourceError, StateSource

AGENCY = "OK-OSDH"
MIN_GAP_S = 3.0
SITE = "https://surveys.health.ok.gov"
TYPES = {"43S": "Assisted Living Center", "40S": "Residential Care Home"}


def roster(source: StateSource) -> list[Home]:
    """Open licensed homes. Codes that end in U are places the state lists as unlicensed."""
    rows = json.loads(source.text(f"{SITE}/Api/facilities")).get("result")
    if not rows:
        raise SourceError("the facility list is empty")
    homes = [
        Home(
            external_id=row["facilityId"].strip(),
            name=" ".join(row["facilityName"].split()),
            city=row["city"].strip().title(),
            source_url=f"{SITE}/Home/FacilityDocuments/{row['facilityId'].strip()}",
            facility_type=TYPES[row["facilityTypeCode"]],
            license_status="LICENSED",
            street=row["street"].strip() or None,
            zip=row["zip"].strip() or None,
            county=row["county"].strip().title() or None,
            phone=row["phoneNumber"].strip() or None,
            # The state prints 0 where it has no bed count on file.
            beds=row["licensedBed"] or None,
            license_number=row["facilityId"].strip(),
            license_type=row["facilitySubType"],
        )
        for row in rows
        if row["facilityTypeCode"] in TYPES and row["status"] == "Open"
    ]
    return sorted(homes, key=lambda home: -(home.beds or 0))


def documents(source: StateSource, home: Home) -> list[dict]:
    """The state's list of filed documents: date, type and page count."""
    source.session.headers["Content-Type"] = "application/json; charset=utf-8"
    body = json.dumps({
        "FacilityId": home.external_id, "FacilityName": "", "County": "", "City": "", "Zip": "",
        "SurveyDocsOnly": False,
    })
    found = json.loads(source.text(f"{SITE}/Api/search", method="POST", data=body))
    if not isinstance(found.get("documents"), list):
        raise SourceError(f"no document list: {str(found)[:200]}")
    return found["documents"]


def read_home(source: StateSource, home: Home) -> Home:
    """Not built. The document list gives a date and a page count, but not whether a visit was a
    complaint or what it found, and the reports don't open from an ordinary public address."""
    raise SourceError("Oklahoma's inspection reports can't be read by this loader")
