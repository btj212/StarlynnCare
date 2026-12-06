#!/usr/bin/env python3
"""
Layer 3: live comparison guards for facility profiles.

Fails when a deployed profile prints a number its data cannot support:

  1. A per-bed figure ("weighted citations per bed") on a home whose bed count
     is blank. The snapshot divides by 1 when beds are null, so that figure is
     really "per home." (Illinois publishes no bed counts.)
  2. A severity figure on a home whose comparison group has no severity coding.
     With no severity, every finding is weighted 1, so the "severity" figure is
     a raw count presented as a judgment. (Oregon codes about 0.5% of findings.)
  3. A profile that does not return HTTP 200 after one retry.

The figure is checked in the visible page, the meta description, and the
JSON-LD, because Google and AI answers quote the last two.

Samples profile URLs from the live sitemaps, so it needs no database access and
can run against a Vercel preview in CI.

Usage:
    python3 scripts/validate/comparison_guard_check.py
    python3 scripts/validate/comparison_guard_check.py --url https://your-preview.vercel.app --per-state 10

Optional env: VERCEL_AUTOMATION_BYPASS_SECRET for protected preview deployments.
FIREWALL_CI_TOKEN is sent as x-starlynn-ci so Bot Protection does not
challenge this script.

Exit 0 = all checks passed. Exit 1 = one or more checks failed.
"""
from __future__ import annotations

import argparse
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate._html_parse import (  # noqa: E402
    LOC_RE,
    extract_jsonld_blocks,
    extract_meta_description,
)
from validate._lib import check, run_all_checks  # noqa: E402

PRODUCTION_URL = "https://www.starlynncare.com"
USER_AGENT = "StarlynnCare-Validator/1.0 (https://www.starlynncare.com; validation bot)"

PER_BED_PHRASE = "weighted citations per bed"

# Visible text when the comparison group has no severity coding.
NO_SEVERITY_MARKERS = ("does not record a severity", "no severity on file")

# Safety net if that sentence is reworded: states whose regulator file carries
# almost no severity in our data (Dec 3 2026 audit: OR 0.5%, IL 12.1% coded).
# Remove a state here once its severity backfill passes the snapshot's
# severity_measured rule.
NO_SEVERITY_STATES = {"oregon", "illinois"}

# The "Licensed beds" stat card with no number after it.
BEDS_BLANK_RE = re.compile(
    r"Licensed beds\s+(?:—|–|-|Not in the state file)",
    re.IGNORECASE,
)


def fetch(url: str, timeout: int = 30) -> tuple[int, str]:
    headers = {"User-Agent": USER_AGENT}
    bypass = os.environ.get("VERCEL_AUTOMATION_BYPASS_SECRET", "").strip()
    if bypass:
        # This header authorizes the request. Do not also send
        # x-vercel-set-bypass-cookie: Vercel answers that with a 307 so a
        # browser can store the bypass, and this client then reports the
        # redirect instead of the sitemap.
        headers["x-vercel-protection-bypass"] = bypass
    cookie = os.environ.get("VERCEL_PROTECTION_COOKIE", "").strip()
    if cookie:
        headers["Cookie"] = cookie
    ci_token = os.environ.get("FIREWALL_CI_TOKEN", "").strip()
    if ci_token:
        headers["x-starlynn-ci"] = ci_token
    # A cookie jar covers a one-time Set-Cookie redirect. The bypass header
    # is copied onto that follow-up request.
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
    req = urllib.request.Request(url, headers=headers)
    try:
        with opener.open(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            if (
                "Protected by Vercel Authentication" in body
                or "Login – Vercel" in body
            ):
                return 401, ""
            return resp.status, body
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # noqa: BLE001 (network errors are reported as -1)
        print(f"    fetch error: {type(e).__name__}: {e}", file=sys.stderr)
        return -1, ""


# The profile database cooldown lasts 45 seconds (src/lib/cache/failureCooldown.ts).
# A retry inside that window fails for the same reason, so wait it out once.
RETRY_WAIT_SECONDS = 50


def fetch_with_retry(url: str) -> tuple[int, str]:
    status, body = fetch(url)
    if status == 200:
        return status, body
    time.sleep(RETRY_WAIT_SECONDS)
    return fetch(url)


def visible_text(html: str) -> str:
    html = re.sub(r"<(script|style|noscript|template)\b.*?</\1>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", html)
    text = (
        text.replace("&nbsp;", " ")
        .replace("&#x27;", "'")
        .replace("&amp;", "&")
        .replace("&mdash;", "—")
    )
    return re.sub(r"\s+", " ", text)


def jsonld_text(html: str) -> str:
    return " ".join(str(block) for block in extract_jsonld_blocks(html))


def sample_profile_paths(base_url: str, per_state: int, seed: int | None) -> list[str]:
    status, index = fetch(f"{base_url}/sitemap.xml")
    if status != 200:
        hint = ""
        if status in (401, 403):
            hint = (
                " (preview is behind Vercel Authentication; "
                "set repo secret VERCEL_AUTOMATION_BYPASS_SECRET)"
            )
        check("sitemap index: HTTP 200", False, f"got {status}{hint}")
        return []
    # Vercel Authentication answers with a redirect to its login page, which
    # ends in HTTP 200. Without this the job only says "no profile URLs found".
    if "Login – Vercel" in index or "vercel.com/sso-api" in index:
        check(
            "sitemap index: not the Vercel login page",
            False,
            "preview is behind Vercel Authentication; set repo secret VERCEL_AUTOMATION_BYPASS_SECRET",
        )
        return []
    rng = random.Random(seed)
    paths: list[str] = []
    for loc in LOC_RE.findall(index):
        if "sitemap-facilities-" not in loc:
            continue
        sitemap_path = re.sub(r"^https?://[^/]+", "", loc)
        s_status, body = fetch(f"{base_url}{sitemap_path}")
        if s_status != 200:
            check(f"{sitemap_path}: HTTP 200", False, f"got {s_status}")
            continue
        profiles = []
        for url in LOC_RE.findall(body):
            path = re.sub(r"^https?://[^/]+", "", url)
            if len([p for p in path.split("/") if p]) == 3:
                profiles.append(path)
        rng.shuffle(profiles)
        paths.extend(profiles[:per_state])
    return paths


def check_profile(base_url: str, path: str) -> None:
    state = path.split("/")[1]
    label = path
    status, html = fetch_with_retry(f"{base_url}{path}")
    ok = status == 200
    if not check(f"{label}: HTTP 200", ok, "" if ok else f"got {status} after one retry"):
        return

    text = visible_text(html)
    meta = extract_meta_description(html) or ""
    ld = jsonld_text(html)
    shown_in = [
        where
        for where, body in (("page", text), ("meta description", meta), ("JSON-LD", ld))
        if PER_BED_PHRASE in body.lower()
    ]

    problems: list[str] = []
    if shown_in and BEDS_BLANK_RE.search(text):
        problems.append(f"per-bed figure with a blank bed count (in {', '.join(shown_in)})")
    no_severity = state in NO_SEVERITY_STATES or any(
        marker in text.lower() for marker in NO_SEVERITY_MARKERS
    )
    if shown_in and no_severity:
        problems.append(f"severity figure where severity is not recorded (in {', '.join(shown_in)})")

    check(f"{label}: comparison guards", not problems, "; ".join(problems))


def main() -> None:
    parser = argparse.ArgumentParser(description="StarlynnCare Layer 3: live comparison guards")
    parser.add_argument("--url", default=PRODUCTION_URL, help="Base URL (production or a preview)")
    parser.add_argument("--per-state", type=int, default=15, help="Profiles sampled per state sitemap")
    parser.add_argument("--delay", type=float, default=0.5, help="Seconds between requests")
    parser.add_argument("--seed", type=int, default=None, help="Fix the sample for a repeat run")
    parser.add_argument("--paths", nargs="*", default=None, help="Check these profile paths instead of sampling")
    args = parser.parse_args()

    base_url = args.url.rstrip("/")
    print("=" * 60)
    print("StarlynnCare: Layer 3, comparison guards")
    print(f"Target: {base_url}")
    print("=" * 60)

    paths = args.paths or sample_profile_paths(base_url, args.per_state, args.seed)
    check("profiles to check", bool(paths), "" if paths else "no profile URLs found")
    # One request at a time. A burst of parallel requests trips the profile
    # database cooldown and turns cold pages into HTTP 500 (see ERRORS.md).
    for path in paths:
        check_profile(base_url, path)
        time.sleep(args.delay)

    run_all_checks("Layer 3 (comparison guards)")


if __name__ == "__main__":
    main()
