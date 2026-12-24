from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
FIXTURES = ROOT / "tests" / "fixtures"


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checker = load_script("check_agent_docs")


def run_checker(fixture: str, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "check_agent_docs.py"),
            "--root",
            str(FIXTURES / fixture),
            *extra,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


class GithubSlugTests(unittest.TestCase):
    def test_matches_github_slug_rules(self) -> None:
        cases = {
            "Setup & Commands": "setup--commands",
            "Pilot (17.10.2026)": "pilot-17102026",
            "Use `code` now": "use-code-now",
            "See [Docs](https://example.com)": "see-docs",
        }
        for heading, expected in cases.items():
            with self.subTest(heading=heading):
                self.assertEqual(checker.github_slug(heading), expected)


class MojibakeTests(unittest.TestCase):
    def test_warns_on_encoded_text(self) -> None:
        self.assertTrue(checker.has_mojibake("Ãœbersicht"))

    def test_skips_lines_that_explain_mojibake(self) -> None:
        self.assertFalse(checker.has_mojibake("Mojibake example: Ã¤"))


class FixtureTests(unittest.TestCase):
    def test_valid_fixture_passes_strict(self) -> None:
        result = run_checker("valid", "--strict")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_broken_fixture_fails(self) -> None:
        result = run_checker("broken", "--strict")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing link target", result.stdout)

    def test_site_absolute_links_are_ignored(self) -> None:
        result = run_checker("site-links", "--strict")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_mojibake_warns(self) -> None:
        result = run_checker("mojibake", "--strict")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("mojibake", result.stdout.lower())


def run_root(root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "check_agent_docs.py"), "--root", str(root), *extra],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def write_valid_agents(root: Path, extra: str = "") -> None:
    (root / "AGENTS.md").write_text(
        "# Root - Agent Context\n\n"
        "## Commands\n\n```bash\npython -m pytest tests/ -q\n```\n\n"
        "## Hard invariants\n\n"
        f"- Keep the focused test green. {extra}\n\n"
        "## Read next\n\n- [Plans](plans/AGENTS.md)\n\n"
        "## Ownership\n\n"
        "Owner: Example | Last reviewed: 2026-11-26 | Review by: 2027-11-26\n",
        encoding="utf-8",
    )


class EnhancedCheckTests(unittest.TestCase):
    def test_same_file_and_duplicate_heading_anchors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "docs" / "a.md").write_text(
                "# A\n\n## Setup\n\nfirst\n\n## Setup\n\nsecond\n", encoding="utf-8"
            )
            (root / "README.md").write_text(
                "# Demo\n\n"
                "[missing](#does-not-exist)\n\n"
                "[second](docs/a.md#setup-1)\n\n"
                "[first](docs/a.md#setup)\n",
                encoding="utf-8",
            )
            (root / ".agent-docs.json").write_text(
                '{"allow_missing_root": true}', encoding="utf-8"
            )
            result = run_root(root, "--json")
            data = json.loads(result.stdout)
            errors = "\n".join(data["errors"])
            self.assertIn("missing anchor: #does-not-exist", errors)
            self.assertIn("missing anchor", errors)
            self.assertNotIn("docs/a.md#setup-1", errors)
            self.assertNotIn("docs/a.md#setup", errors)

    def test_required_sections_by_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "plans").mkdir()
            write_valid_agents(root)
            (root / "plans" / "AGENTS.md").write_text(
                "# Plans\n\nParent: [Root](../AGENTS.md)\n\n"
                "## Ownership\n\n"
                "Owner: Example | Last reviewed: 2026-11-26 | Review by: 2027-11-26\n",
                encoding="utf-8",
            )
            (root / ".agent-docs.json").write_text(
                '{"required_sections_by_path": {"plans/AGENTS.md": []}}',
                encoding="utf-8",
            )
            result = run_root(root, "--strict", "--json")
            data = json.loads(result.stdout)
            self.assertNotIn(
                "plans/AGENTS.md: recommended section missing",
                "\n".join(data["warnings"]),
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_evidence_paths_and_lines_are_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src" / "app.py").write_text("one\ntwo\nthree\n", encoding="utf-8")
            write_valid_agents(
                root,
                extra="Evidence: `src/app.py:2`, `src/app.py:99`, `missing.py:1`.",
            )
            result = run_root(root, "--json")
            data = json.loads(result.stdout)
            warnings = "\n".join(data["warnings"])
            self.assertIn("evidence line out of range", warnings)
            self.assertIn("evidence path not found", warnings)
            self.assertNotIn("src/app.py:2", warnings)

    def test_documented_commands_are_checked_against_manifests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "scripts").mkdir()
            (root / "scripts" / "run.py").write_text("print('ok')\n", encoding="utf-8")
            (root / "package.json").write_text(
                '{"scripts": {"build": "vite build"}}', encoding="utf-8"
            )
            (root / "AGENTS.md").write_text(
                "# Root - Agent Context\n\n"
                "## Commands\n\n```bash\n"
                "npm run build\n"
                "npm run missing\n"
                "python scripts/run.py\n"
                "python scripts/nope.py\n"
                "```\n\n"
                "## Hard invariants\n\n- Tests stay green.\n\n"
                "## Read next\n\n- [README](README.md)\n\n"
                "## Ownership\n\n"
                "Owner: Example | Last reviewed: 2026-11-26 | Review by: 2027-11-26\n",
                encoding="utf-8",
            )
            (root / "README.md").write_text("# Demo\n", encoding="utf-8")
            result = run_root(root, "--json")
            data = json.loads(result.stdout)
            warnings = "\n".join(data["warnings"])
            self.assertIn("npm script not found in any package.json: missing", warnings)
            self.assertIn("Python script path not found: scripts/nope.py", warnings)
            self.assertNotIn("npm script not found in any package.json: build", warnings)
            self.assertNotIn("Python script path not found: scripts/run.py", warnings)


if __name__ == "__main__":
    unittest.main()
