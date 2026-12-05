#!/usr/bin/env python3
"""Ask the site to rebuild specific facility profile and inspections pages.

POST /api/revalidate-profiles with Authorization: Bearer $REVALIDATE_SECRET
and JSON {"paths", "facilityIds"}. The route accepts a facility profile,
its inspections page, or a city hub.

A missing secret skips the post, unless REQUIRE_REVALIDATE=1, which exits
so a scheduled job cannot look green while those pages stay stale for
seven days.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

STATE_SLUGS = {
    "AZ": "arizona",
    "CA": "california",
    "CO": "colorado",
    "IL": "illinois",
    "MN": "minnesota",
    "MO": "missouri",
    "OR": "oregon",
    "PA": "pennsylvania",
    "TX": "texas",
    "UT": "utah",
    "WA": "washington",
}

PATH_BATCH = 400
ID_BATCH = 200


def city_path(state_code: str, city_slug: str | None) -> str | None:
    state = STATE_SLUGS.get((state_code or "").upper())
    if not state or not city_slug:
        return None
    return f"/{state}/{city_slug}"


def profile_paths(state_code: str, city_slug: str | None, slug: str | None) -> list[str]:
    state = STATE_SLUGS.get((state_code or "").upper())
    if not state or not city_slug or not slug:
        return []
    base = f"/{state}/{city_slug}/{slug}"
    return [base, f"{base}/inspections"]


def post_profile_revalidation(paths: list[str], facility_ids: list[str]) -> None:
    """Post paths and snapshot tags. No-op when both lists are empty."""
    if not paths and not facility_ids:
        return
    secret = os.environ.get("REVALIDATE_SECRET", "").strip()
    if not secret:
        message = f"REVALIDATE_SECRET unset; not posting {len(paths)} paths"
        if os.environ.get("REQUIRE_REVALIDATE") == "1":
            sys.exit(message)
        print(message, flush=True)
        return

    origin = os.environ.get("REVALIDATE_ORIGIN", "https://www.starlynncare.com").rstrip("/")
    url = origin + "/api/revalidate-profiles"
    path_at = 0
    id_at = 0
    posted = 0
    while path_at < len(paths) or id_at < len(facility_ids):
        path_slice = paths[path_at : path_at + PATH_BATCH]
        id_slice = facility_ids[id_at : id_at + ID_BATCH]
        _post_once(url, secret, path_slice, id_slice)
        posted += len(path_slice)
        path_at += PATH_BATCH
        id_at += ID_BATCH
    print(f"Revalidated {posted} paths ({len(facility_ids)} snapshot tags).", flush=True)


def _post_once(url: str, secret: str, paths: list[str], facility_ids: list[str]) -> None:
    body = json.dumps({"paths": paths, "facilityIds": facility_ids}).encode()
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {secret}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        sys.exit(f"revalidate failed: HTTP {exc.code} {detail}")
    except urllib.error.URLError as exc:
        sys.exit(f"revalidate failed: {exc.reason}")
