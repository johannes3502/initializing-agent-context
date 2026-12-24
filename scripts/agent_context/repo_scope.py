"""Shared repository scope helpers for the agent-context scripts.

One place for directory exclusions, hidden-directory policy, git worktree
detection, and `.agent-docs.json` loading so the scanner, checker, and command
extractor do not drift apart.
"""

from __future__ import annotations

import fnmatch
import json
import os
import subprocess
from pathlib import Path
from typing import Any, Iterable, Iterator

DEFAULT_SKIP_DIRS = {
    ".git", ".hg", ".svn",
    "node_modules", "bower_components", "jspm_packages",
    "venv", ".venv", "env", ".env.d", "virtualenv",
    "dist", "build", "out", "target", "bin", "obj",
    ".next", ".nuxt", ".svelte-kit", ".output", ".vite-cache", ".vite",
    ".rsbuild", ".angular", ".expo", ".webpack",
    "coverage", ".nyc_output", "htmlcov",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".nox",
    "__pycache__", ".ipynb_checkpoints",
    "test-results", "playwright-report", "blob-report",
    ".cache", ".parcel-cache", ".turbo", ".eslintcache", ".stylelintcache",
    ".gradle", ".idea", ".vscode", ".fleet",
    "vendor", "Pods", "DerivedData", ".terraform", ".terragrunt-cache",
    "nworktree", "worktrees", ".worktrees",
    ".yarn", ".pnpm-store", ".npm",
}

ALLOWED_HIDDEN_DIRS = {
    ".github", ".gitlab", ".kilo", ".claude", ".cursor", ".agents",
    ".devcontainer", ".config",
}


def rel_posix(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def load_agent_docs_config(root: Path, override: str | None = None) -> dict[str, Any]:
    """Load the repository's `.agent-docs.json` (and optional override).

    Invalid JSON is ignored here; the checker reports its own warning when it
    loads configuration. Scanner/smoke only need the scope keys.
    """
    result: dict[str, Any] = {}
    candidates: list[Path] = []
    if override:
        candidates.append(Path(override))
    candidates.append(root / ".agent-docs.json")
    for candidate in candidates:
        if not candidate.exists():
            continue
        try:
            loaded = json.loads(read_text(candidate))
        except json.JSONDecodeError:
            continue
        if isinstance(loaded, dict):
            result.update(loaded)
    return result


def git_worktree_paths(root: Path) -> set[Path]:
    """Return resolved worktree paths reported by git for this repository."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "worktree", "list", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    if result.returncode != 0:
        return set()
    paths: set[Path] = set()
    for line in result.stdout.splitlines():
        if not line.startswith("worktree "):
            continue
        raw = line[len("worktree "):].strip()
        if not raw:
            continue
        try:
            paths.add(Path(raw).resolve())
        except OSError:
            continue
    return paths


def _inside_worktree(path: Path, worktrees: Iterable[Path]) -> bool:
    for worktree in worktrees:
        if path == worktree or worktree in path.parents:
            return True
    return False


def iter_files(
    root: Path,
    *,
    skip_dirs: Iterable[str] = (),
    allowed_hidden: Iterable[str] = ALLOWED_HIDDEN_DIRS,
    exclude_globs: Iterable[str] = (),
    worktrees: Iterable[Path] | None = None,
    auto_worktrees: bool = True,
    max_files: int | None = None,
    skip_symlinks: bool = True,
) -> Iterator[Path]:
    """Walk a repository with one shared exclusion policy.

    - `skip_dirs`: directory names to prune (default set is not implied; callers
      pass `DEFAULT_SKIP_DIRS` or their configured replacement).
    - Hidden directories are pruned unless in `allowed_hidden`.
    - Git worktrees inside the repo are pruned automatically unless
      `auto_worktrees=False`; explicit `worktrees` overrides auto detection.
    - `exclude_globs` match paths relative to the repo root with fnmatch.
    """
    root = root.resolve()
    skip = set(skip_dirs)
    hidden = set(allowed_hidden)
    globs = list(exclude_globs)
    if worktrees is None:
        worktree_set = git_worktree_paths(root) if auto_worktrees else set()
    else:
        worktree_set = {path.resolve() for path in worktrees}
    worktree_set.discard(root)

    count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        kept: list[str] = []
        for name in sorted(dirnames):
            candidate = current / name
            if name in skip:
                continue
            if name.startswith(".") and name not in hidden:
                continue
            try:
                if candidate.is_symlink():
                    continue
                resolved = candidate.resolve()
            except OSError:
                continue
            if _inside_worktree(resolved, worktree_set):
                continue
            kept.append(name)
        dirnames[:] = kept

        for name in sorted(filenames):
            path = current / name
            try:
                if skip_symlinks and path.is_symlink():
                    continue
            except OSError:
                continue
            relative = rel_posix(path, root)
            if any(fnmatch.fnmatch(relative, pattern) for pattern in globs):
                continue
            yield path
            count += 1
            if max_files is not None and count >= max_files:
                return
