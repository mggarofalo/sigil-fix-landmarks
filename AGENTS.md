# AGENTS.md

This file provides guidance to AI agents working with code in this repository.

## Prerequisites

- Python 3.9+ (stdlib only, no runtime dependencies). Sigil runs the plugin with its bundled Python 3.
- [ruff](https://docs.astral.sh/ruff/) for linting and formatting (`pip install ruff` or `brew install ruff`).

## Development Workflow

### Branching

Single-trunk model: `main` is the only long-lived branch and is protected (PR required, CI must pass,
no force-push). Cut a short-lived `<type>/<slug>` branch off `main` (use a worktree under `.worktrees/`
for parallel work), open a PR, and **squash-merge to `main`**.

**Never close or merge a pull request you did not open in the current session.**

### Commits

[Conventional Commits](https://www.conventionalcommits.org/): `<type>(<scope>): <description>`.
Types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`. Scopes: `plugin`, `cli`, `core`.
The PR title becomes the squash commit message, so it must follow the same format.

## Build and Test Commands

These match CI (`.github/workflows/ci.yml`, job `Build & Test`):

```bash
ruff check .
ruff format --check .
python3 -m unittest discover -s tests -b -v
python3 build_plugin.py            # -> dist/FixLandmarks_v<version>.zip
python3 tests/sample_epub.py       # regenerate samples/broken-landmarks.epub
```

## Architecture

```
FixLandmarks/landmarks_core.py   Pure repair logic: fix_landmarks(nav_xhtml) -> (fixed, log). The ONE copy.
FixLandmarks/plugin.py           Sigil glue: run(bk) uses bk.epub_version/getnavid/readfile/writefile.
FixLandmarks/plugin.xml          Sigil plugin manifest (name, type=edit, version).
fix_epub.py                      CLI: finds the nav via container.xml -> OPF, rewrites the ZIP.
build_plugin.py                  Zips FixLandmarks/ into dist/ for Sigil's Add Plugin dialog.
tests/                           unittest suite, synthetic sample EPUB builder, nav fixture.
samples/broken-landmarks.epub    Synthetic book with the two bugs, for manual testing.
```

Key rules:

- `fix_landmarks` exists only in `landmarks_core.py`. The plugin imports it (Sigil puts the plugin
  folder on `sys.path`); the CLI inserts `FixLandmarks/` into `sys.path` and imports it. Never copy it.
- If you add a file the plugin needs, add it to `FILES` in `build_plugin.py`.
- The Sigil API used is `bookcontainer.py` in Sigil's `src/Resource_Files/plugin_launchers/python/`.
  Check it before using a new `bk.*` call (e.g. `manifest_epub3_iter()` yields 6-tuples).
- CLI ZIP rewrite: `mimetype` first, STORED, no extra field; all other entries keep order and
  content; only the nav entry changes. Unchanged books are never written.

## Coding Standards

- Stdlib only. Keep `landmarks_core.py` free of Sigil and file-system code (pure string in, string out).
- Repairs must be idempotent: running a fixed book again reports no changes. Add a test for every new rule.
- Do not commit real book content. Test fixtures are nav markup only, or synthetic books built by
  `tests/sample_epub.py`.
