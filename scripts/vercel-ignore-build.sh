#!/usr/bin/env bash
# Vercel runs this before every build (ignoreCommand in vercel.json).
# Exit 0 skips the build. Exit 1 builds.
#
# A build is skipped only when every file changed since the last build is in
# SKIP. A new folder, an unknown file or a failed git command always builds.
#
# Do not add:
#   data/      two files in it are imported by src/lib/wa-review/loadQueue.ts
#   supabase/  a migration can change what cached pages show, and a deploy is
#              what clears that cache
SKIP=(
  ':(exclude).claude'
  ':(exclude).cursor'
  ':(exclude).github'
  ':(exclude)docs'
  ':(exclude)logs'
  ':(exclude)scrapers'
  ':(exclude)scripts'
  ':(exclude,glob)*.md' # root notes only: MEMORY.md, ERRORS.md, CLAUDE.md
)

build() {
  echo "Build: $1"
  exit 1
}

# The last commit built for this branch, not HEAD^. One push can hold a site
# change followed by a notes commit, and HEAD^ would see only the notes.
base="$VERCEL_GIT_PREVIOUS_SHA"

if [ -z "$base" ] && [ "$VERCEL_ENV" = "preview" ]; then
  # First push of a branch: compare with the commit where it left main.
  # Vercel clones 10 commits of one branch, so main has to be fetched.
  repo="https://github.com/$VERCEL_GIT_REPO_OWNER/$VERCEL_GIT_REPO_SLUG.git"
  GIT_TERMINAL_PROMPT=0 timeout 30 git fetch --quiet --depth=200 "$repo" main &&
    base=$(git merge-base HEAD FETCH_HEAD)
fi

[ -n "$base" ] || build "no earlier build to compare with"
# Redeploying the same commit is how a new environment variable goes live.
[ "$base" != "$(git rev-parse HEAD)" ] || build "same commit deployed again"

git diff --quiet "$base" HEAD -- . "${SKIP[@]}"
case $? in
  0)
    echo "Skip: nothing the site uses changed since ${base:0:9}"
    exit 0
    ;;
  1) build "site files changed since ${base:0:9}" ;;
  *) build "could not compare with ${base:0:9}" ;;
esac
