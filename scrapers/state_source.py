"""Shared reader for state licensing sites that publish inspections online.

One polite client for every new-state loader:
  * robots.txt is read first. A missing file (404 or 410) means no rules were
    set. A file that cannot be read for any other reason closes the site.
  * One request at a time per host, never faster than ``min_gap_s``.
  * A bot check, a 401, 403 or 429 stops the run (``SourceBlocked``). It is
    never retried under another name or address.
  * Pages are kept on disk, so a stopped run carries on where it ended.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urlencode, urlparse

import requests

USER_AGENT = "Mozilla/5.0 (compatible; StarlynnCareBot/1.0)"

# Text that only a challenge page carries. Site banners don't match these, and
# neither does the background script Cloudflare adds to ordinary pages.
_CHALLENGE_MARKS = (
    "cf-chl-",
    "<title>just a moment",
    "px-captcha",
    "request unsuccessful. incapsula",
)


class SourceBlocked(RuntimeError):
    """The state site refused the loader, or its rules do. Stop; don't work around it."""


class SourceError(RuntimeError):
    """A page failed for an ordinary reason (timeout, 5xx, 404)."""


def parse_robots(body: str) -> list[tuple[str, bool]]:
    """(pattern, allow) pairs for the ``*`` group."""
    rules: list[tuple[str, bool]] = []
    in_star, last_was_agent = False, False
    for raw in body.splitlines():
        field, sep, value = raw.split("#", 1)[0].strip().partition(":")
        if not sep:
            continue
        field, value = field.strip().lower(), value.strip()
        if field == "user-agent":
            if not last_was_agent:
                in_star = False
            in_star = in_star or value == "*"
            last_was_agent = True
            continue
        last_was_agent = False
        if in_star and field in ("allow", "disallow") and value:
            rules.append((value, field == "allow"))
    return rules


def rules_allow(rules: list[tuple[str, bool]], url: str) -> bool:
    """Longest matching rule wins, and Allow wins a tie."""
    parts = urlparse(url)
    target = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    best, allowed = -1, True
    for pattern, allow in rules:
        regex = "^" + re.escape(pattern).replace(r"\*", ".*").replace(r"\$", "$")
        if re.match(regex, target) and (len(pattern) > best or (len(pattern) == best and allow)):
            best, allowed = len(pattern), allow
    return allowed


def challenge_mark(body: str) -> str:
    """The mark that shows this page is a bot check, or an empty string."""
    head = body[:20000].lower()
    return next((mark for mark in _CHALLENGE_MARKS if mark in head), "")


class StateSource:
    def __init__(
        self,
        cache_dir: Path | None = None,
        min_gap_s: float = 3.0,
        timeout_s: float = 60.0,
        tries: int = 3,
    ) -> None:
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.cache_dir = cache_dir
        self.min_gap_s = min_gap_s
        self.timeout_s = timeout_s
        self.tries = tries
        self.requests_made = 0
        self._rules: dict[str, list[tuple[str, bool]]] = {}
        self._last: dict[str, float] = {}

    def _wait(self, host: str) -> None:
        pause = self._last.get(host, 0.0) + self.min_gap_s - time.monotonic()
        if pause > 0:
            time.sleep(pause)
        self._last[host] = time.monotonic()

    def robots_rules(self, url: str) -> list[tuple[str, bool]]:
        parts = urlparse(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._rules:
            self._wait(parts.netloc)
            try:
                resp = self.session.get(f"{origin}/robots.txt", timeout=self.timeout_s)
            except requests.RequestException as exc:
                raise SourceBlocked(f"{origin}/robots.txt could not be read: {type(exc).__name__}") from exc
            if resp.status_code in (404, 410):
                self._rules[origin] = []
            elif resp.ok and not challenge_mark(resp.text):
                # A site that answers every address with its own web page has no robots file.
                is_page = resp.text.lstrip()[:200].lower().startswith(("<!doctype", "<html"))
                self._rules[origin] = [] if is_page else parse_robots(resp.text)
            else:
                raise SourceBlocked(f"{origin}/robots.txt answered {resp.status_code}")
        return self._rules[origin]

    def _cache_file(self, method: str, url: str, data: dict[str, str] | None) -> Path | None:
        if self.cache_dir is None:
            return None
        key = f"{method} {url} {urlencode(sorted(data.items())) if data else ''}"
        return self.cache_dir / f"{hashlib.sha256(key.encode()).hexdigest()[:32]}.bin"

    def fetch(
        self,
        url: str,
        *,
        method: str = "GET",
        data: dict[str, str] | None = None,
        use_cache: bool = True,
    ) -> bytes:
        """The body of a page that answered 200. Raises on anything else."""
        cached = self._cache_file(method, url, data)
        if use_cache and cached is not None and cached.is_file():
            return cached.read_bytes()
        if not rules_allow(self.robots_rules(url), url):
            raise SourceBlocked(f"robots.txt disallows {url}")
        host = urlparse(url).netloc
        problem = ""
        for attempt in range(self.tries):
            self._wait(host)
            self.requests_made += 1
            try:
                resp = self.session.request(method, url, data=data, timeout=self.timeout_s)
            except requests.RequestException as exc:
                problem = type(exc).__name__
                time.sleep(5 * (attempt + 1))
                continue
            kind = resp.headers.get("Content-Type", "")
            if resp.status_code in (401, 403, 429):
                raise SourceBlocked(f"{resp.status_code} from {url}")
            if resp.headers.get("cf-mitigated") or ("html" in kind and challenge_mark(resp.text)):
                raise SourceBlocked(f"bot check at {url} (HTTP {resp.status_code}, {challenge_mark(resp.text) or 'header'})")
            if resp.status_code >= 500:
                problem = f"HTTP {resp.status_code}"
                time.sleep(5 * (attempt + 1))
                continue
            if resp.status_code != 200:
                raise SourceError(f"HTTP {resp.status_code} from {url}")
            if cached is not None:
                cached.parent.mkdir(parents=True, exist_ok=True)
                cached.write_bytes(resp.content)
            return resp.content
        raise SourceError(f"{problem} from {url}")

    def text(self, url: str, **kwargs: object) -> str:
        return self.fetch(url, **kwargs).decode("utf-8", "replace")  # type: ignore[arg-type]


def save_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1, default=str))
