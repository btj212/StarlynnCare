#!/usr/bin/env python3
"""
Refresh Texas from the two HHSC files: the active license directory and the
assisted living visit history.

Directory (public, al.xlsx). A home is matched by license number, then by the
state's facility ID, because HHSC gives a re-licensed home a new license number
and keeps its ID. A match is updated in place and keeps its slug. A home that
left the directory is marked CLOSED. A new home is inserted with
publishable = false. This script never sets publishable to true.

Visit history (HHSC records response, one row per visit). It has no license
number, so it joins on the facility ID. It gives the rule code and a
scope/severity letter for each violation. It does not give what the inspector
wrote. inspector_narrative stays null, and description holds the rule that was
cited, in our words, from scrapers/data/tx_rule_tags.csv. The site labels it
"Regulation cited" (deficiencyTextIsRuleOnly).

That file covers the rule numbers HHSC has used since 2023. Before then the same
numbers meant other rules, so a citation older than TAGS_SINCE gets no rule text.

Letters (26 TAC 553.751): A-C potential for minimal harm, D-F potential for more
than minimal harm, G-I actual harm, J-L immediate threat. Within each group the
scope is isolated, pattern, widespread. "0" is a cited violation with no letter.

Everything runs in one transaction, which first copies every Texas facility row
to the backup schema. Without --write the same statements run and are rolled
back, so a dry run tests the real thing. Undo is in the docstring of each step.

Usage:
  python3 scrapers/tx_hhsc_refresh.py --directory al.xlsx --closures alf_closures.xlsx
  python3 scrapers/tx_hhsc_refresh.py --directory al.xlsx --visits visits.csv.gz --write
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import re
import sys
import unicodedata
import uuid
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator

SCRAPERS_DIR = Path(__file__).resolve().parent
if str(SCRAPERS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRAPERS_DIR))

from tx_alf_ingest import build_facility_row, build_header_map, cell, find_header_row, load_env, to_date  # noqa: E402

SOURCE_AGENCY = "TX HHSC LTCR"
STATUS_SOURCE = "Texas HHSC assisted living directory"
SEARCH_PAGE = "https://tulip.hhs.texas.gov/TULIP/s/ltc-provider-search"
VISIT_TYPES = {"Health": "Health Visit", "LSC": "Life Safety Code"}
NAMESPACE = uuid.UUID("6f1d3c5e-2f0b-5b7a-9a43-7b1f8b0c9d21")
TAGS_FILE = SCRAPERS_DIR / "data" / "tx_rule_tags.csv"
TAGS_SINCE = "2023-07-01"
# Two cases where a tag after that date may not mean what the January 2023 list
# says, so the citation keeps its code and gets no rule text:
# - HHSC renumbered the staff-record tags about the end of 2024. P-1947, P-1949
#   and P-1952 appear, and P-1936 and P-1945 all but stop.
# - A follow-up keeps the numbers of the visit it follows. Visits in one event
#   share the first four characters of the event ID.
RENUMBERED = range(1918, 1958)
RENUMBERED_SINCE = "2024-12-31"
OLD_EVENT_BEFORE = "2023-01-01"
VIOLATION = re.compile(r"(P-\d+)\s*s/s:\s*([A-L0])")

# Always taken from the directory for a matched home.
REFRESH = (
    "license_number", "license_type", "tx_license_class", "beds", "phone",
    "operator_name", "management_company", "license_expiration",
    "tx_license_effective", "tx_license_expiration", "tx_license_initial",
    "tx_state_region", "tx_hhsc_suboffice", "tx_county",
    "tx_alzheimer_certified", "tx_alzheimer_capacity", "tx_alzheimer_cert_no",
    "tx_alzheimer_cert_effective", "tx_alzheimer_cert_expiration",
)
# Follow the certificate, and only when it was gained or lost.
CERTIFICATE = (
    "serves_memory_care", "memory_care_designation", "care_category",
    "memory_care_disclosure_filed", "memory_care_disclosure_source",
)
INSERT_COLUMNS = (
    "state_code", "name", "license_number", "license_type", "street", "city", "zip",
    "city_slug", "slug", "beds", "facility_type", "certification_type", "operator_name",
    "management_company", "phone", "latitude", "longitude", "source_url",
    "care_category", "serves_memory_care", "memory_care_designation",
    "license_status", "license_expiration", "publishable",
    "mc_signal_explicit_name", "mc_signal_chain_name", "mc_review_status",
    "memory_care_disclosure_filed", "memory_care_disclosure_source",
    "mc_signal_apfm_listed", "mc_signal_caring_listed",
    "tx_license_class", "tx_alzheimer_certified", "tx_facility_id", "tx_alzheimer_capacity",
    "tx_alzheimer_cert_no", "tx_alzheimer_cert_effective", "tx_alzheimer_cert_expiration",
    "tx_license_effective", "tx_license_expiration", "tx_license_initial",
    "tx_state_region", "tx_hhsc_suboffice", "tx_county",
)


def severity_and_scope(letter: str | None) -> tuple[int | None, str | None]:
    """A-L to (1-4, isolated/pattern/widespread). "0" and anything else has neither."""
    text = (letter or "").strip().upper()
    if len(text) != 1 or not "A" <= text <= "L":
        return None, None
    n = ord(text) - ord("A")
    return n // 3 + 1, ("isolated", "pattern", "widespread")[n % 3]


def parse_violations(text: str | None) -> list[tuple[str, str]]:
    """Stops on text it cannot read. A dropped violation would make the visit look clean."""
    found = VIOLATION.findall(text or "")
    if len(found) != (text or "").count("s/s") or (not found and (text or "").strip() not in ("", "(none)")):
        raise ValueError(f"Violations not understood: {text!r}")
    return found


def load_rules(path: Path = TAGS_FILE) -> dict[str, str]:
    with open(path, newline="", encoding="utf-8") as f:
        return {r["code"]: f"{r['rule']} (26 TAC §{r['section']})" for r in csv.DictReader(f)}


def six(raw: Any) -> str:
    """Facility IDs and licenses are six digits with leading zeros."""
    digits = re.sub(r"\D", "", str(raw or "").split(".")[0])
    return digits.zfill(6) if digits else ""


CITY_NAMES = {"Mckinney": "McKinney", "Mcallen": "McAllen", "Desoto": "DeSoto"}


def tidy(text: str | None) -> str | None:
    """Drop invisible characters. Some directory rows carry a left-to-right mark."""
    if text is None:
        return None
    return "".join(c for c in text if unicodedata.category(c) != "Cf").strip()


def tidy_name(text: str | None) -> str | None:
    """Title case turns "II" into "Ii"."""
    text = re.sub(r"\b(Ii|Iii|Iv|Vi|Vii|Viii|Ix|Lp)\b", lambda m: m[0].upper(), tidy(text) or "")
    return re.sub(r"\bMckinney\b", "McKinney", text) or None


def rule_text(rules: dict[str, str], code: str, day: str, event_began: str) -> str | None:
    if day < TAGS_SINCE or event_began < OLD_EVENT_BEFORE:
        return None
    if int(code[2:]) in RENUMBERED and day >= RENUMBERED_SINCE:
        return None
    return rules.get(code)


def read_directory(path: Path) -> list[dict[str, Any]]:
    from openpyxl import load_workbook

    ws = load_workbook(path, read_only=True, data_only=True).worksheets[0]
    head, cells = find_header_row(ws)
    idx = build_header_map(cells)
    out = []
    for raw in ws.iter_rows(min_row=head + 2, values_only=True):
        if not any(raw):
            continue
        row = build_facility_row(raw, idx, phase1_publishable_false=True)
        if not row:
            continue
        row["tx_facility_id"] = six(row["tx_facility_id"])
        row["name"] = tidy_name(row["name"])
        for key in ("street", "city"):
            row[key] = tidy(row[key])
        row["city"] = CITY_NAMES.get(row["city"], row["city"])
        # Outside Texas means a bad pair, not a home.
        if row["latitude"] is not None and not (25.5 < row["latitude"] < 36.7 and -106.9 < row["longitude"] < -93.3):
            row["latitude"] = row["longitude"] = None
        out.append(row)
    return out


def read_closures(path: Path) -> dict[str, date]:
    from openpyxl import load_workbook

    ws = load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    head = next(i for i, r in enumerate(rows[:20]) if r and "Facility ID" in r)
    idx = build_header_map([str(c or "") for c in rows[head]])
    out: dict[str, date] = {}
    for raw in rows[head + 1:]:
        when = to_date(cell(raw, idx, "Date of Closure"))
        fid = six(cell(raw, idx, "Facility ID"))
        if fid and when and when > out.get(fid, date.min):
            out[fid] = when
    return out


def plan_directory(
    directory: list[dict[str, Any]], stored: list[dict[str, Any]]
) -> dict[str, list[Any]]:
    """Pair each directory row with a stored home. No database, so it can be tested."""
    by_license = {six(r["license_number"]): r for r in stored}
    by_fid: dict[str, list[dict[str, Any]]] = {}
    for r in stored:
        if six(r["tx_facility_id"]):
            by_fid.setdefault(six(r["tx_facility_id"]), []).append(r)
    plan: dict[str, list[Any]] = {"update": [], "insert": [], "relicensed": [], "conflict": [], "gone": []}
    used: set[str] = set()
    for row in directory:
        hit = by_license.get(row["license_number"])
        same_id = by_fid.get(row["tx_facility_id"], [])
        if hit is None and len(same_id) == 1:
            hit = same_id[0]
            plan["relicensed"].append((row, hit))
        elif hit is None and same_id:
            # Not sure which home this is, so neither is closed.
            used.update(r["id"] for r in same_id)
            plan["conflict"].append((row, None))
            continue
        if hit is None:
            plan["insert"].append(row)
            continue
        if hit["id"] in used:
            plan["conflict"].append((row, hit))
            continue
        used.add(hit["id"])
        plan["update"].append((row, hit))
    plan["gone"] = [r for r in stored if r["id"] not in used and r["license_status"] != "CLOSED"]
    return plan


def changed_fields(row: dict[str, Any], hit: dict[str, Any]) -> dict[str, Any]:
    fields = {k: row[k] for k in REFRESH if row[k] != hit[k] and not (row[k] is None and k in ("phone", "beds"))}
    if "license_number" in fields:
        # A new license is often a new owner and a new name. The slug stays.
        fields["name"] = row["name"]
    if bool(row["tx_alzheimer_certified"]) != bool(hit["tx_alzheimer_certified"]):
        fields.update({k: row[k] for k in CERTIFICATE})
    return fields


def read_visits(path: Path) -> Iterator[dict[str, str]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def visit_rows(
    visits: Iterable[dict[str, str]],
    homes: dict[str, str],
    known_events: set[str],
    other_dates: set[tuple[str, str]],
    batch: str,
    rules: dict[str, str],
) -> tuple[list[tuple], list[tuple], Counter]:
    """Rows for inspections and deficiencies, plus what was left out and why."""
    tally: Counter = Counter()
    inspections, deficiencies = [], []
    visits = list(visits)
    began: dict[tuple[str, str], str] = {}
    for v in visits:
        family = (six(v["STATEID"]), v["EVENTID"][:4])
        began[family] = min(v["EXIT_DATE"][:10], began.get(family, "9999"))
    for v in visits:
        home = homes.get(six(v["STATEID"]))
        if not v["STATEID"].strip():
            tally["no facility ID in the state's file"] += 1
            continue
        if home is None:
            tally["home not in the database"] += 1
            continue
        event = f"tx-fvh:{v['EVENTID']}"
        if event in known_events:
            tally["already loaded"] += 1
            continue
        day = v["EXIT_DATE"][:10]
        if (home, day) in other_dates:
            tally["an older source already has that date"] += 1
            continue
        cited = parse_violations(v["StateViolations"])
        iid = uuid.uuid5(NAMESPACE, event)
        blank = lambda key: v.get(key) or None  # noqa: E731
        raw = {
            "abbrev": "ALF", "pia_source": True, "pia_batch": batch, "fvh_event_id": v["EVENTID"],
            "tx_facility_id": six(v["STATEID"]), "visit_type": v["VisitType"],
            "visit_sequence": blank("VisitSequence"), "full_book": blank("FullBook"),
            "full_book_type": blank("FullBookType"), "investigation": blank("Investigation"),
            "infection_control": blank("InfectionControl"), "survey_location": blank("SurveyLocation"),
            "cares_region": blank("CARES Region"), "entrance_date": blank("EntranceDate"), "exit_date": day,
            "facility_name_at_visit": blank("NAME"), "address_at_visit": blank("Address"),
            "city_at_visit": blank("City"), "zip_at_visit": blank("Zip"),
            "raw_state_violations": v["StateViolations"],
        }
        inspections.append((
            iid, home, day, VISIT_TYPES[v["VisitType"]], v["Investigation"] == "Yes", len(cited),
            SOURCE_AGENCY, event, json.dumps(raw), SEARCH_PAGE,
        ))
        for n, (code, letter) in enumerate(cited):
            severity, scope = severity_and_scope(letter)
            deficiencies.append((
                uuid.uuid5(NAMESPACE, f"{event}#{n}"), iid, code, day, severity, scope, letter,
                None if letter == "0" else letter, 
                rule_text(rules, code, day, began[(six(v["STATEID"]), v["EVENTID"][:4])]),
                severity == 4,
            ))
        tally["to load"] += 1
    tally["citations to load"] = len(deficiencies)
    return inspections, deficiencies, tally


def fetch_stored(cur: Any) -> list[dict[str, Any]]:
    cols = ["id", "name", "slug", "city_slug", "tx_facility_id", "license_status", *REFRESH]
    cur.execute(f"SELECT id::text, {', '.join(cols[1:])} FROM facilities WHERE state_code = 'TX'")
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def apply_directory(cur: Any, plan: dict[str, list[Any]], closures: dict[str, date], as_of: str) -> None:
    """Undo: restore the columns from backup.<table> by id, and delete rows whose id is not in it."""
    now = datetime.now(timezone.utc)
    for row, hit in plan["update"]:
        fields = changed_fields(row, hit)
        if hit["license_status"] != "LICENSED":
            fields |= {"license_status": "LICENSED", "license_closed_date": None, "license_status_detail": None}
        fields |= {"license_status_source": STATUS_SOURCE, "license_status_checked_at": now}
        sets = ", ".join(f"{k} = %({k})s" for k in fields)
        cur.execute(f"UPDATE facilities SET {sets}, updated_at = now() WHERE id = %(id)s", {**fields, "id": hit["id"]})
    for hit in plan["gone"]:
        when = closures.get(six(hit["tx_facility_id"]))
        cur.execute(
            """UPDATE facilities SET license_status = 'CLOSED', license_closed_date = %s, publishable = false,
                 license_status_source = %s, license_status_checked_at = %s, license_status_detail = %s,
                 updated_at = now() WHERE id = %s""",
            (when, STATUS_SOURCE, now, f"Not in the state's list of active licenses dated {as_of}", hit["id"]),
        )
    cols = [*INSERT_COLUMNS, "license_status_source", "license_status_checked_at"]
    values = ", ".join(f"%({c})s" for c in cols)
    cur.executemany(
        f"INSERT INTO facilities ({', '.join(cols)}) VALUES ({values})",
        [{**r, "publishable": False, "license_status_source": STATUS_SOURCE, "license_status_checked_at": now}
         for r in plan["insert"]],
    )


def apply_visits(cur: Any, inspections: list[tuple], deficiencies: list[tuple]) -> None:
    """Undo: DELETE FROM inspections WHERE raw_data->>'pia_batch' = '<batch>'. Citations cascade."""
    cur.executemany(
        """INSERT INTO inspections (id, facility_id, inspection_date, inspection_type, is_complaint,
             total_deficiency_count, source_agency, source_event_id, raw_data, source_url)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)""",
        inspections,
    )
    cur.executemany(
        """INSERT INTO deficiencies (id, inspection_id, code, cited_date, severity, scope,
             state_severity_raw, scope_severity_code, description, immediate_jeopardy)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        deficiencies,
    )
    cur.execute(
        """UPDATE facilities f SET last_inspection_date = m.d
           FROM (SELECT facility_id, max(inspection_date) d FROM inspections
                 WHERE source_event_id LIKE 'tx-fvh:%%' GROUP BY 1) m
           WHERE m.facility_id = f.id AND f.state_code = 'TX'
             AND (f.last_inspection_date IS NULL OR f.last_inspection_date < m.d)"""
    )


# For rows an earlier loader saved without these. Undo: set the columns back to null.
FILL_LETTERS = """
UPDATE deficiencies d
SET severity = (ascii(d.scope_severity_code) - 65) / 3 + 1,
    scope = (ARRAY['isolated','pattern','widespread'])[(ascii(d.scope_severity_code) - 65) % 3 + 1]
FROM inspections i
WHERE i.id = d.inspection_id AND i.source_event_id LIKE 'tx-fvh:%'
  AND d.scope_severity_code ~ '^[A-L]$' AND d.severity IS NULL
"""
# The SQL twin of rule_text(), for visits already stored.
FILL_RULES = f"""
WITH want AS (
  SELECT d.id, CASE
      WHEN i.inspection_date < '{TAGS_SINCE}' THEN NULL
      WHEN min(i.inspection_date) OVER (PARTITION BY i.facility_id, substr(i.source_event_id, 8, 4)) < '{OLD_EVENT_BEFORE}' THEN NULL
      WHEN substr(d.code, 3)::int BETWEEN {RENUMBERED.start} AND {RENUMBERED.stop - 1} AND i.inspection_date >= '{RENUMBERED_SINCE}' THEN NULL
      ELSE %s::jsonb ->> d.code END AS rule
  FROM inspections i LEFT JOIN deficiencies d ON d.inspection_id = i.id
  WHERE i.source_event_id LIKE 'tx-fvh:%%'
)
UPDATE deficiencies d SET description = want.rule
FROM want WHERE want.id = d.id AND d.description IS DISTINCT FROM want.rule
"""
# The earlier loader made up an address per visit, and HHSC has no page there.
# The column cannot be null, so it names the state's search page instead. The
# site does not print that as a report link (stateReportLink).
# Undo: 'https://hhs.texas.gov/ltcr-pia/' || license || '#' || date || '#' || event id.
REPLACE_DEAD_LINKS = """
UPDATE inspections SET source_url = %s
WHERE source_event_id LIKE 'tx-fvh:%%' AND source_url IS DISTINCT FROM %s
"""

# Rows two earlier loaders took from HHSC's provider search: penalty orders,
# which repeat violations already counted at a visit, and visit headers with no
# result, which read as "No findings". HHSC's visit file replaces them.
# Undo: insert both backup tables back.
OLDER_SOURCES = "state_code = 'TX') AND coalesce(source_event_id, '') NOT LIKE 'tx-fvh:%'"


def retire_older_sources(cur: Any, batch: str) -> None:
    visits, citations = f"backup.{batch}_older_inspections", f"backup.{batch}_older_deficiencies"
    cur.execute(f"CREATE TABLE {visits} AS SELECT * FROM inspections WHERE facility_id IN (SELECT id FROM facilities WHERE {OLDER_SOURCES}")
    cur.execute(f"CREATE TABLE {citations} AS SELECT * FROM deficiencies WHERE inspection_id IN (SELECT id FROM {visits})")
    cur.execute(f"DELETE FROM deficiencies WHERE id IN (SELECT id FROM {citations})")
    print("Older citations moved to backup:", cur.rowcount)
    cur.execute(f"DELETE FROM inspections WHERE id IN (SELECT id FROM {visits})")
    print("Older visits moved to backup:", cur.rowcount)
    cur.execute(
        """UPDATE facilities f SET last_inspection_date = m.d
           FROM (SELECT facility_id, max(inspection_date) d FROM inspections
                 WHERE source_event_id LIKE 'tx-fvh:%' GROUP BY 1) m
           WHERE m.facility_id = f.id AND f.state_code = 'TX' AND f.last_inspection_date IS DISTINCT FROM m.d"""
    )
    print("Last visit dates set:", cur.rowcount)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--directory", type=Path)
    ap.add_argument("--closures", type=Path)
    ap.add_argument("--visits", type=Path)
    ap.add_argument("--fill", action="store_true", help="Set severity, scope and rule text on visits already loaded")
    ap.add_argument("--retire-older-sources", action="store_true", help="Move the rows HHSC's visit file replaces to backup tables")
    ap.add_argument("--existing-homes-only", action="store_true", help="Update and close, but do not add new homes")
    ap.add_argument("--as-of", default=date.today().isoformat(), help="Date of the directory file")
    ap.add_argument("--batch", default=f"tx_hhsc_{datetime.now():%Y%m%d_%H%M}")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9_]+", args.batch):
        ap.error("--batch is lowercase letters, digits and underscores")

    import psycopg

    load_env()
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        sys.exit("DATABASE_URL is not set")
    # One transaction. Any failure leaves the database as it was.
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL statement_timeout = '10min'")
        if args.directory or args.visits:
            table = f"backup.{args.batch}_facilities"
            cur.execute(f"CREATE TABLE {table} AS SELECT * FROM facilities WHERE state_code = 'TX'")
            print(f"Copied every Texas home to {table}")
        aliases: dict[str, str] = {}
        if args.directory:
            directory = read_directory(args.directory)
            if len(directory) < 1500:
                sys.exit(f"Only {len(directory)} homes in the directory file. Stopping.")
            plan = plan_directory(directory, fetch_stored(cur))
            if args.existing_homes_only:
                plan["insert"] = []
            closures = read_closures(args.closures) if args.closures else {}
            print(f"Directory homes: {len(directory)}")
            print("Plan:", {k: len(v) for k, v in plan.items()})
            diff = Counter(k for r, h in plan["update"] for k in changed_fields(r, h))
            print("Fields that change:", dict(diff.most_common()))
            print("Gone with a closure date:", sum(six(h["tx_facility_id"]) in closures for h in plan["gone"]))
            for row, hit in plan["conflict"]:
                print("  not written, matches two homes:", row["license_number"], row["tx_facility_id"])
            for row, hit in plan["update"]:
                if row["tx_facility_id"] != six(hit["tx_facility_id"]):
                    # HHSC's two files can disagree on the ID. Keep ours and accept either.
                    aliases[row["tx_facility_id"]] = hit["id"]
                    print("  same license, two state IDs:", row["license_number"], hit["tx_facility_id"], row["tx_facility_id"])
            if len(plan["gone"]) > 100:
                sys.exit("More than 100 homes would close. Stopping.")
            apply_directory(cur, plan, closures, args.as_of)
        if args.visits:
            cur.execute("SELECT tx_facility_id, id::text FROM facilities WHERE state_code = 'TX' AND tx_facility_id IS NOT NULL")
            pairs = [(six(f), i) for f, i in cur.fetchall()]
            shared = {f for f, n in Counter(f for f, _ in pairs).items() if n > 1}
            if shared:
                print("State IDs on two homes, visits not loaded:", sorted(shared))
            homes = aliases | {f: i for f, i in pairs if f not in shared}
            cur.execute("""SELECT i.facility_id::text, i.inspection_date::text, i.source_event_id, i.inspection_type
                           FROM inspections i JOIN facilities f ON f.id = i.facility_id WHERE f.state_code = 'TX'""")
            rows = cur.fetchall()
            known = {e for _, _, e, _ in rows if e}
            other = {(f, d) for f, d, e, t in rows if not (e or "").startswith("tx-fvh:") and t != "Administrative Penalty"}
            insp, defs, tally = visit_rows(read_visits(args.visits), homes, known, other, args.batch, load_rules())
            print("Visits:", dict(tally))
            apply_visits(cur, insp, defs)
        if args.retire_older_sources:
            retire_older_sources(cur, args.batch)
        if args.fill:
            cur.execute(FILL_LETTERS)
            print("Citations given a severity and scope:", cur.rowcount)
            cur.execute(FILL_RULES, (json.dumps(load_rules()),))
            print("Citations whose rule text changed:", cur.rowcount)
            cur.execute(REPLACE_DEAD_LINKS, (SEARCH_PAGE, SEARCH_PAGE))
            print("Dead report links replaced:", cur.rowcount)
        cur.execute("""SELECT count(*), count(*) FILTER (WHERE license_status = 'LICENSED'), count(*) FILTER (WHERE publishable)
                       FROM facilities WHERE state_code = 'TX'""")
        print("Texas homes, licensed, publishable:", cur.fetchone())
        if not args.write:
            conn.rollback()
            print("Dry run. Nothing was saved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
