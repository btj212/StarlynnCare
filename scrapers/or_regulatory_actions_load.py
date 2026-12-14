#!/usr/bin/env python3
"""Load Oregon portal regulatory actions into or_regulatory_actions.

The unique key is (facility_id, reference_number). Sanction plus allegation
is not unique: the same sanction and allegation can be two Details pages.

Default is a dry run. A database write happens only with --write.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Callable

from scrapers.or_violations_ingest import (
    MIN_SLEEP_SEC,
    LiveState,
    RunStopped,
    RunSummary,
    allow_raw,
    as_text,
    build_loader_session,
    definition_pairs,
    detail_url,
    digest,
    fetch_list_pages,
    fetch_portal,
    get_conn,
    guard_cli,
    incident_number,
    iter_table_rows,
    list_page_ok,
    list_page_url,
    load_env,
    load_facilities,
    none_if_blank,
    parse_mdy,
    parse_page_of,
    parse_records_found,
    portal_texts_equal,
    date_is_sane,
    jsonb_text,
    raw_data_is_clean,
    read_pages_dir,
    source_is_complete,
    relative_archive_path,
    write_committed_row,
    rule_codes_in,
    valid_archive_path,
)

UA = "StarlynnCare-Research/1.0 (blake@starlynncare.com)"

ACTION_RAW_KEYS = (
    "Provider ID",
    "Name",
    "Provider type",
    "Sanction",
    "Allegation",
    "Type",
    "Effective date",
    "End date",
    "Reference number",
    "Description",
    "Rule(s) Violated",
    "Findings",
)

LIST_UPSERT_SQL = """
INSERT INTO or_regulatory_actions (
    facility_id, provider_external_id, reference_number, sanction_number,
    action_type, allegation, effective_date, end_date, rule_codes,
    detail_status, list_source_url, source_url, raw_data, loaded_at
) VALUES (
    %(facility_id)s, %(provider_external_id)s, %(reference_number)s, %(sanction_number)s,
    %(action_type)s, %(allegation)s, %(effective_date)s, %(end_date)s, %(rule_codes)s,
    'list_only',
    %(list_source_url)s, %(source_url)s, %(raw_data)s::jsonb, now()
)
ON CONFLICT (facility_id, reference_number) DO UPDATE SET
    provider_external_id = EXCLUDED.provider_external_id,
    sanction_number = EXCLUDED.sanction_number,
    action_type = EXCLUDED.action_type,
    allegation = EXCLUDED.allegation,
    effective_date = EXCLUDED.effective_date,
    end_date = EXCLUDED.end_date,
    list_source_url = EXCLUDED.list_source_url,
    raw_data = EXCLUDED.raw_data,
    loaded_at = now()
WHERE or_regulatory_actions.detail_status <> 'detail_loaded'
"""

DETAIL_UPDATE_SQL = """
UPDATE or_regulatory_actions SET
    sanction_number = %(sanction_number)s,
    action_type = %(action_type)s,
    allegation = %(allegation)s,
    effective_date = %(effective_date)s,
    end_date = %(end_date)s,
    description = %(description)s,
    rules_violated = %(rules_violated)s,
    findings = %(findings)s,
    rule_codes = %(rule_codes)s,
    detail_status = 'detail_loaded',
    source_url = %(source_url)s,
    source_sha256 = %(source_sha256)s,
    source_bytes = %(source_bytes)s,
    source_archive_path = %(source_archive_path)s,
    raw_data = %(raw_data)s::jsonb,
    loaded_at = now()
WHERE facility_id = %(facility_id)s
  AND reference_number = %(reference_number)s
  AND detail_status = 'list_only'
"""

LIST_ONLY_SQL = """
SELECT facility_id::text, provider_external_id, reference_number,
       sanction_number, allegation, action_type
FROM or_regulatory_actions
WHERE detail_status = 'list_only'
"""


@dataclass
class ActionListRow:
    provider_id: str | None
    name: str | None
    provider_type: str | None
    sanction_number: str | None
    allegation: str | None
    action_type: str | None
    effective_date: date | None
    raw_effective: str | None
    end_date: date | None
    raw_end: str | None
    reference_number: str | None


@dataclass
class ActionListPage:
    rows: list[ActionListRow]
    header_total: int | None
    page_number: int | None
    page_count: int | None


@dataclass
class ActionDetail:
    effective_date: date | None
    end_date: date | None
    reference_number: str | None
    allegation: str | None
    description: str | None
    rules_violated: str | None
    rule_codes: list[str]
    findings: str | None
    sanction_number: str | None
    raw: dict[str, str]


@dataclass
class StoredAction:
    facility_id: str
    provider_external_id: str
    reference_number: str
    sanction_number: str
    allegation: str | None
    action_type: str | None


def action_details_ok(status: int, body: bytes | str | None) -> bool:
    if status != 200 or body is None:
        return False
    text = as_text(body)
    if not text.strip():
        return False
    return 'id="forAppModalBody"' in text and "<dt>Reference number</dt>" in text


def parse_action_list_page(body: bytes | str) -> ActionListPage:
    text = as_text(body)
    rows: list[ActionListRow] = []
    for href, cells in iter_table_rows(text):
        while len(cells) < 8:
            cells.append(None)
        provider, name, provider_type, sanction, allegation, action_type, raw_eff, raw_end = cells[:8]
        rows.append(
            ActionListRow(
                provider_id=provider,
                name=name,
                provider_type=provider_type,
                sanction_number=sanction,
                allegation=allegation,
                action_type=action_type,
                effective_date=parse_mdy(raw_eff),
                raw_effective=raw_eff,
                end_date=parse_mdy(raw_end),
                raw_end=raw_end,
                reference_number=incident_number(href),
            )
        )
    page_number, page_count = parse_page_of(text)
    return ActionListPage(rows, parse_records_found(text), page_number, page_count)


def parse_action_details(body: bytes | str) -> ActionDetail:
    pairs = definition_pairs(as_text(body))
    rules = none_if_blank(pairs.get("Rule(s) Violated"))
    return ActionDetail(
        effective_date=parse_mdy(pairs.get("Effective date")),
        end_date=parse_mdy(pairs.get("End date")),
        reference_number=none_if_blank(pairs.get("Reference number")),
        allegation=none_if_blank(pairs.get("Allegation")),
        description=none_if_blank(pairs.get("Description")),
        rules_violated=rules,
        rule_codes=rule_codes_in(rules),
        findings=none_if_blank(pairs.get("Findings")),
        sanction_number=none_if_blank(pairs.get("Sanction")),
        raw=allow_raw(pairs, ACTION_RAW_KEYS),
    )


def _note_reject(summary: RunSummary, message: str) -> None:
    summary.rejected += 1
    summary.messages.append(message)


def ingest_action_list(
    conn: object,
    pages: list[tuple[str, bytes]],
    *,
    write: bool,
    providers: list[str] | None = None,
    limit: int | None = None,
) -> RunSummary:
    summary = RunSummary(dry_run=not write)
    facilities = load_facilities(conn)
    provider_filter = set(providers) if providers else None
    seen = 0
    for label, content in pages:
        if not list_page_ok(200, content):
            _note_reject(summary, f"list page rejected {label}")
            continue
        page = parse_action_list_page(content)
        summary.parsed_per_page.append((label, len(page.rows)))
        if page.header_total is not None:
            summary.header_total = page.header_total
        source = list_page_url("RegulatoryActions", page.page_number or 1)
        for row in page.rows:
            if limit is not None and seen >= limit:
                break
            seen += 1
            if provider_filter is not None and row.provider_id not in provider_filter:
                continue
            if not row.reference_number:
                summary.skipped_rows.append(f"blank reference provider={row.provider_id}")
                continue
            if not row.sanction_number:
                summary.skipped_rows.append(f"blank sanction reference={row.reference_number}")
                continue
            if row.effective_date is None:
                summary.skipped_rows.append(
                    f"unparseable effective date reference={row.reference_number} raw={row.raw_effective}"
                )
                continue
            if not date_is_sane(row.effective_date):
                summary.skip("date_before_1990", f"reference={row.reference_number}")
                continue
            if not row.provider_id or row.provider_id not in facilities:
                summary.skipped_provider += 1
                continue
            # An end date earlier than the effective date is stored as published.
            raw = allow_raw(
                {
                    "Provider ID": row.provider_id,
                    "Name": row.name or "",
                    "Provider type": row.provider_type or "",
                    "Sanction": row.sanction_number,
                    "Allegation": row.allegation or "",
                    "Type": row.action_type or "",
                    "Effective date": row.raw_effective or "",
                    "End date": row.raw_end or "",
                    "Reference number": row.reference_number,
                },
                ACTION_RAW_KEYS,
            )
            if not raw_data_is_clean(raw):
                summary.skip("raw_data_rejected", f"reference={row.reference_number}")
                continue
            params = {
                "facility_id": facilities[row.provider_id],
                "provider_external_id": row.provider_id,
                "reference_number": row.reference_number,
                "sanction_number": row.sanction_number,
                "action_type": row.action_type,
                "allegation": row.allegation,
                "effective_date": row.effective_date,
                "end_date": row.end_date,
                "rule_codes": [],
                "list_source_url": source,
                "source_url": source,
                "raw_data": jsonb_text(raw),
            }
            if not write:
                summary.loaded += 1
                continue
            try:
                write_committed_row(conn, LIST_UPSERT_SQL, params)
            except Exception as exc:
                summary.skip(
                    "database_error",
                    f"reference={row.reference_number} {type(exc).__name__}",
                )
                continue
            summary.loaded += 1
        if limit is not None and seen >= limit:
            break
    summary.print()
    return summary


def select_action_list_only(conn: object) -> list[StoredAction]:
    with conn.cursor() as cur:  # type: ignore[attr-defined]
        cur.execute(LIST_ONLY_SQL)
        rows = cur.fetchall()
    return [
        StoredAction(
            facility_id=str(facility_id),
            provider_external_id=str(provider),
            reference_number=str(reference),
            sanction_number=str(sanction),
            allegation=allegation,
            action_type=action_type,
        )
        for facility_id, provider, reference, sanction, allegation, action_type in rows
    ]


def ingest_action_details(
    conn: object,
    fetch: Callable[[str], tuple[int, bytes]],
    *,
    write: bool,
    archive_dir: Path | None,
    providers: list[str] | None = None,
    limit: int | None = None,
    rows: list[StoredAction] | None = None,
) -> RunSummary:
    summary = RunSummary(dry_run=not write)
    stored = rows if rows is not None else select_action_list_only(conn)
    provider_filter = set(providers) if providers else None
    issued = 0
    failures = 0
    try:
        for row in stored:
            if limit is not None and issued >= limit:
                break
            if provider_filter is not None and row.provider_external_id not in provider_filter:
                continue
            issued += 1
            url = detail_url("RegulatoryActions", row.reference_number)
            status, body = fetch(url)
            if not action_details_ok(status, body):
                failures += 1
                _note_reject(summary, f"details rejected {row.reference_number}")
                if failures >= 3:
                    raise RunStopped("three consecutive failures")
                continue
            failures = 0
            detail = parse_action_details(body)
            if not portal_texts_equal(detail.reference_number, row.reference_number):
                _note_reject(summary, f"reference mismatch {row.reference_number}")
                continue
            if not portal_texts_equal(detail.sanction_number, row.sanction_number):
                _note_reject(summary, f"sanction mismatch {row.reference_number}")
                continue
            if detail.effective_date is None:
                _note_reject(summary, f"details missing effective date {row.reference_number}")
                continue
            if not date_is_sane(detail.effective_date):
                summary.skip("date_before_1990", f"reference={row.reference_number}")
                continue
            sha, nbytes = digest(body)
            rel = relative_archive_path(
                "actions", row.provider_external_id, row.reference_number, sha
            )
            if not valid_archive_path(rel):
                _note_reject(summary, f"archive path rejected {row.reference_number}")
                continue
            if not raw_data_is_clean(detail.raw):
                summary.skip("raw_data_rejected", f"reference={row.reference_number}")
                continue
            if not source_is_complete(sha, nbytes):
                summary.skip("source_incomplete", f"reference={row.reference_number}")
                continue
            params = {
                "facility_id": row.facility_id,
                "reference_number": row.reference_number,
                "sanction_number": detail.sanction_number,
                "action_type": row.action_type,
                "allegation": detail.allegation,
                "effective_date": detail.effective_date,
                "end_date": detail.end_date,
                "description": detail.description,
                "rules_violated": detail.rules_violated,
                "findings": detail.findings,
                "rule_codes": detail.rule_codes,
                "source_url": url,
                "source_sha256": sha,
                "source_bytes": nbytes,
                "source_archive_path": rel,
                "raw_data": jsonb_text(detail.raw),
            }
            if not write:
                summary.loaded += 1
                continue
            if archive_dir is None:
                raise RuntimeError("detail --write requires --archive-dir")
            try:
                write_committed_row(
                    conn,
                    DETAIL_UPDATE_SQL,
                    params,
                    archive=(archive_dir, rel, body),
                )
            except Exception as exc:
                summary.skip(
                    "database_error",
                    f"reference={row.reference_number} {type(exc).__name__}",
                )
                continue
            summary.loaded += 1
    except RunStopped as exc:
        summary.stopped = f"{exc}; done {summary.loaded}"
        summary.print()
        raise RunStopped(summary.stopped) from exc
    summary.print()
    return summary


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Load Oregon portal regulatory actions into or_regulatory_actions."
    )
    parser.add_argument("--pages-dir", help="Directory of saved list pages. No network.")
    parser.add_argument("--live", action="store_true", help="GET portal pages. Read-only HTTP.")
    parser.add_argument("--mode", choices=("list", "detail"), default="list")
    parser.add_argument("--provider", action="append", default=[])
    parser.add_argument("--limit", type=int, default=None, help="Max rows or requests, not characters.")
    parser.add_argument("--sleep", type=float, default=MIN_SLEEP_SEC)
    parser.add_argument("--archive-dir")
    parser.add_argument("--write", action="store_true", help="Write to the database. Default is dry run.")
    parser.add_argument("--dry-run", action="store_true", help="Parse only. This is the default.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    write = guard_cli(args)
    if args.live and args.pages_dir:
        print("ERROR: pass only one of --live or --pages-dir", file=sys.stderr)
        raise SystemExit(2)
    if args.mode == "list" and not args.live and not args.pages_dir:
        print("ERROR: list mode needs --pages-dir or --live", file=sys.stderr)
        raise SystemExit(2)
    if args.mode == "detail" and not args.live:
        print("ERROR: detail mode requires --live", file=sys.stderr)
        raise SystemExit(2)
    if write and args.mode == "detail" and not args.archive_dir:
        print("ERROR: detail --write requires --archive-dir", file=sys.stderr)
        raise SystemExit(2)
    load_env()
    providers = list(args.provider) or None
    archive = Path(args.archive_dir) if args.archive_dir else None
    if args.mode == "list" and args.pages_dir:
        pages = read_pages_dir(Path(args.pages_dir))
        conn = get_conn()
        try:
            ingest_action_list(conn, pages, write=write, providers=providers, limit=args.limit)
        finally:
            conn.close()
        return
    session = build_loader_session()
    state = LiveState()
    if args.mode == "list":
        pages, stopped = fetch_list_pages(
            session, "RegulatoryActions", state, sleep_s=args.sleep, limit=args.limit
        )
        if stopped and not pages:
            print(f"stopped: {stopped}", file=sys.stderr)
            raise SystemExit(1)
        conn = get_conn()
        try:
            ingest_action_list(conn, pages, write=write, providers=providers, limit=args.limit)
        finally:
            conn.close()
        if stopped:
            print(f"stopped: {stopped}", file=sys.stderr)
            raise SystemExit(1)
        return
    conn = get_conn()
    try:
        def fetch(url: str) -> tuple[int, bytes]:
            return fetch_portal(session, url, state, sleep_s=args.sleep)

        try:
            ingest_action_details(
                conn,
                fetch,
                write=write,
                archive_dir=archive,
                providers=providers,
                limit=args.limit,
            )
        except RunStopped as exc:
            print(f"stopped: {exc}", file=sys.stderr)
            raise SystemExit(1) from exc
    finally:
        conn.close()


if __name__ == "__main__":
    main()
