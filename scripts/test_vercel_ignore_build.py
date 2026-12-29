"""Why these tests exist.

vercel-ignore-build.sh decides whether a commit reaches the live site. If it
skips a commit that changed a page, the site goes stale and nothing reports an
error. So every doubtful case must build, and the site must never read a file
from a folder the script skips.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "vercel-ignore-build.sh"
SKIPPED_FOLDERS = re.findall(r"':\(exclude\)([\w.-]+)'", SCRIPT.read_text())

SKIP, BUILD = 0, 1


class Repo:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.start = self.commit("src/page.tsx")

    def git(self, *args: str) -> str:
        done = subprocess.run(["git", *args], cwd=self.path, check=True, capture_output=True, text=True)
        return done.stdout.strip()

    def commit(self, *files: str) -> str:
        for name in files:
            target = self.path / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("a") as handle:
                handle.write("changed\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "change")
        return self.git("rev-parse", "HEAD")

    def decide(self, previous: str = "", env: str = "production") -> int:
        # The script fetches main from GitHub. Point that address at this repo.
        settings = {
            "PATH": os.environ["PATH"],
            "HOME": str(self.path),
            "VERCEL_ENV": env,
            "VERCEL_GIT_PREVIOUS_SHA": previous,
            "VERCEL_GIT_REPO_OWNER": "owner",
            "VERCEL_GIT_REPO_SLUG": "site",
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": f"url.file://{self.path}.insteadOf",
            "GIT_CONFIG_VALUE_0": "https://github.com/owner/site.git",
        }
        return subprocess.run(["bash", str(SCRIPT)], cwd=self.path, env=settings, capture_output=True).returncode


@pytest.fixture()
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


@pytest.mark.parametrize(
    "path",
    ["MEMORY.md", "docs/plan.md", "scrapers/load.py", "scripts/job.py", ".github/workflows/job.yml"],
)
def test_skips_files_the_site_does_not_use(repo: Repo, path: str) -> None:
    repo.commit(path)
    assert repo.decide(repo.start) == SKIP


@pytest.mark.parametrize(
    "path",
    [
        "src/page.tsx",
        "src/content/guide.md",
        "public/photo.jpg",
        "data/queue.json",
        "supabase/migrations/0200_counts.sql",
        "package-lock.json",
        "vercel.json",
        "new-folder/file.txt",
    ],
)
def test_builds_anything_else(repo: Repo, path: str) -> None:
    repo.commit(path, "MEMORY.md")
    assert repo.decide(repo.start) == BUILD


def test_builds_a_site_change_pushed_under_a_notes_commit(repo: Repo) -> None:
    repo.commit("src/page.tsx")
    repo.commit("MEMORY.md")
    assert repo.decide(repo.start) == BUILD


def test_builds_a_page_moved_into_a_skipped_folder(repo: Repo) -> None:
    (repo.path / "docs").mkdir()
    repo.git("mv", "src/page.tsx", "docs/page.tsx")
    repo.git("commit", "-q", "-m", "move")
    assert repo.decide(repo.start) == BUILD


def test_builds_when_the_same_commit_is_redeployed(repo: Repo) -> None:
    assert repo.decide(repo.start) == BUILD


def test_builds_when_the_last_build_is_unknown(repo: Repo) -> None:
    repo.commit("MEMORY.md")
    assert repo.decide() == BUILD
    assert repo.decide("0" * 40) == BUILD


def test_first_push_of_a_branch_is_compared_with_main(repo: Repo) -> None:
    repo.git("checkout", "-q", "-b", "notes")
    repo.commit("MEMORY.md")
    assert repo.decide(env="preview") == SKIP

    repo.git("checkout", "-q", "-b", "page", "main")
    repo.commit("src/page.tsx")
    repo.commit("MEMORY.md")
    assert repo.decide(env="preview") == BUILD


def test_the_site_reads_nothing_from_a_skipped_folder() -> None:
    assert "docs" in SKIPPED_FOLDERS and "scripts" in SKIPPED_FOLDERS
    folders = "|".join(re.escape(name) for name in SKIPPED_FOLDERS)
    climbs_out = re.compile(rf"""["'`](?:\.\./)+(?:{folders})/""")
    from_root = re.compile(rf"""cwd\(\)\s*,\s*["'`](?:{folders})["'`/]""")
    sources = [
        *(p for p in (REPO / "src").rglob("*") if p.suffix in {".ts", ".tsx", ".css", ".mjs"}),
        REPO / "next.config.ts",
        REPO / "postcss.config.mjs",
    ]
    readers = [
        str(p.relative_to(REPO))
        for p in sources
        if climbs_out.search(p.read_text()) or from_root.search(p.read_text())
    ]
    assert readers == []
