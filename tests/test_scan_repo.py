from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
FIXTURES = ROOT / "tests" / "fixtures"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scan = load_script("scan_repo")


class ScanTests(unittest.TestCase):
    def test_scan_fixture_returns_json(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "scan_repo.py"),
                "--root",
                str(FIXTURES / "valid"),
                "--json",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["state"]["state"], "S3")
        self.assertIsInstance(data["units"], list)

    def test_worktree_files_are_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "root"}', encoding="utf-8")
            wt = root / "wt" / "wt-one"
            wt.mkdir(parents=True)
            (wt / "package.json").write_text('{"name": "copy"}', encoding="utf-8")
            with mock.patch(
                "agent_context.repo_scope.git_worktree_paths",
                return_value={wt.resolve()},
            ):
                files = scan.walk_files(root, 1000, set(), {})
                fact = scan.build_fact_sheet(root, files, 4)
            paths = {path.relative_to(root).as_posix() for path in files}
            self.assertNotIn("wt/wt-one/package.json", paths)
            self.assertFalse(any(unit["path"].startswith("wt") for unit in fact["units"]))

    def test_skill_only_repo_is_not_s3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text("print('hi')\n", encoding="utf-8")
            (root / "SKILL.md").write_text("# A skill\n", encoding="utf-8")
            files = scan.walk_files(root, 1000, set(), {})
            fact = scan.build_fact_sheet(root, files, 4)
            self.assertNotEqual(fact["state"]["state"], "S3")


if __name__ == "__main__":
    unittest.main()
