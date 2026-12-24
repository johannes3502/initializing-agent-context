from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from agent_context import repo_scope  # noqa: E402


class RepoScopeTests(unittest.TestCase):
    def test_iter_files_skips_worktrees_hidden_and_excludes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = [
                root / "src" / "app.py",
                root / "docs" / "page.md",
                root / "wt" / "wt-one" / "src" / "copy.py",
                root / ".hidden" / "secret.txt",
                root / ".github" / "workflows" / "ci.yml",
            ]
            for path in files:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("x\n", encoding="utf-8")
            worktree = (root / "wt" / "wt-one").resolve()
            seen = {
                path.relative_to(root).as_posix()
                for path in repo_scope.iter_files(
                    root,
                    skip_dirs=repo_scope.DEFAULT_SKIP_DIRS,
                    worktrees={worktree},
                )
            }
            self.assertIn("src/app.py", seen)
            self.assertIn("docs/page.md", seen)
            self.assertIn(".github/workflows/ci.yml", seen)
            self.assertNotIn("wt/wt-one/src/copy.py", seen)
            self.assertNotIn(".hidden/secret.txt", seen)

            excluded = {
                path.relative_to(root).as_posix()
                for path in repo_scope.iter_files(
                    root,
                    skip_dirs=repo_scope.DEFAULT_SKIP_DIRS,
                    worktrees={worktree},
                    exclude_globs=["docs/**"],
                )
            }
            self.assertNotIn("docs/page.md", excluded)

    def test_worktree_paths_empty_without_git(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(repo_scope.git_worktree_paths(Path(tmp)), set())


if __name__ == "__main__":
    unittest.main()
