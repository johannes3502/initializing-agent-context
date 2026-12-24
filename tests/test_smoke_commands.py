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


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


smoke = load_script("smoke_commands")


def classify(command: str, cwd: str = ".") -> str:
    category, _ = smoke.classify(
        {"command": command, "cwd": cwd, "file": "test", "line": 1}
    )
    return category


class ClassificationTests(unittest.TestCase):
    def test_expected_categories(self) -> None:
        cases = [
            ("pytest --collect-only -q", "safe"),
            ("python -m pytest --help", "safe"),
            ("npx tsc --noEmit", "safe"),
            ("npx tsc --showConfig", "safe"),
            ("python -m pytest tests/ -q", "test"),
            ("python -m venv .venv", "setup"),
            ("choco install tesseract --version=5.3.3", "setup"),
            ("npm run build", "build"),
            ("git status", "info"),
            ("cat README.md", "info"),
            ("docker compose config", "info"),
            (
                '& "$pg\\postgres.exe" -D data -p 55432 -h 127.0.0.1',
                "unknown",
            ),
            ("docker compose --env-file .env up -d", "dangerous"),
            ("rm -rf build", "dangerous"),
            ("service nginx restart", "dangerous"),
            ("python -m compileall -q src/redis_service src/shared", "unknown"),
            ("down -v", "skip"),
        ]
        for command, expected in cases:
            with self.subTest(command=command):
                self.assertEqual(classify(command), expected)

    def test_arbitrary_scripts_with_help_are_not_safe(self) -> None:
        cases = [
            "python script.py --help",
            "python script.py --list",
            "python3 evil.py --version",
            "bash script.sh --help",
            "sh run.sh --list",
            "npm run custom -- --help",
            "npm run custom -- --version",
        ]
        for command in cases:
            with self.subTest(command=command):
                self.assertNotIn(classify(command), {"safe", "info"})

    def test_secret_reads_are_skipped(self) -> None:
        for command in ("cat .env", "cat ~/.ssh/id_rsa", "Get-Content .env"):
            with self.subTest(command=command):
                self.assertEqual(classify(command), "skip")

    def test_working_directory_escape_is_skipped(self) -> None:
        for cwd in ("..", "../outside", "a/../../outside", "/etc", "C:\\Windows"):
            with self.subTest(cwd=cwd):
                self.assertEqual(classify("git status", cwd=cwd), "skip")

    def test_compound_commands_are_skipped(self) -> None:
        self.assertEqual(classify("cd app && pytest"), "skip")


class ExtractionTests(unittest.TestCase):
    def test_extract_tracks_cwd_and_shell(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text(
                "# Demo\n\n"
                "```bash\n"
                "cd app\n"
                "pytest -q\n"
                "```\n\n"
                "```powershell\n"
                "$env:FOO = 'bar'\n"
                "Get-ChildItem\n"
                "```\n",
                encoding="utf-8",
            )
            commands = smoke.extract(root / "README.md", root)
            self.assertEqual(len(commands), 3)
            self.assertEqual(commands[0]["cwd"], "app")
            self.assertEqual(commands[0]["shell"], "bash")
            self.assertEqual(commands[1]["shell"], "powershell")


class SafetyTests(unittest.TestCase):
    def test_cwd_escape_never_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            (Path(tmp) / "outside.py").write_text(
                "from pathlib import Path; Path('escaped.txt').write_text('x')",
                encoding="utf-8",
            )
            item = {"command": "python outside.py", "cwd": "..", "shell": "bash"}
            smoke.run_one(item, root, 5)
            self.assertEqual(item["status"], "error")
            self.assertFalse((Path(tmp) / "escaped.txt").exists())

    def test_help_flag_script_never_executes_as_safe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# Demo\n\n## Commands\n\n```bash\n"
                "python script.py --help\n"
                "cat .env\n"
                "cat README.md\n"
                "```\n",
                encoding="utf-8",
            )
            (root / "script.py").write_text(
                "from pathlib import Path; Path('ran.txt').write_text('x')",
                encoding="utf-8",
            )
            (root / ".env").write_text("CANARY=secret\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPTS / "smoke_commands.py"), "--root", str(root), "--run-safe", "--json"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["summary"]["executed"], 0)
            self.assertFalse((root / "ran.txt").exists())

    def test_dangerous_category_requires_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# Demo\n\n## Commands\n\n```bash\nrm -rf build\n```\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPTS / "smoke_commands.py"), "--root", str(root), "--run", "dangerous"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("--allow-dangerous", result.stderr)

    def test_unknown_category_requires_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# Demo\n\n## Commands\n\n```bash\ncustom-tool --flag\n```\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPTS / "smoke_commands.py"), "--root", str(root), "--run", "unknown"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("--allow-unknown", result.stderr)

    def test_invalid_category_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, str(SCRIPTS / "smoke_commands.py"), "--root", tmp, "--run", "nonsense"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("unknown category", result.stderr)

    def test_run_uses_explicit_argv_not_shell_true(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            item = {"command": "pytest --collect-only", "cwd": ".", "shell": "bash"}
            completed = mock.Mock(returncode=0, stdout="ok", stderr="")
            with mock.patch("subprocess.run", return_value=completed) as run:
                smoke.run_one(item, root, 5)
            args, kwargs = run.call_args
            self.assertFalse(kwargs["shell"])
            self.assertIsInstance(args[0], list)
            self.assertEqual(item["status"], "pass")


class JsonOutputTests(unittest.TestCase):
    def test_json_mode_is_pure_json(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "smoke_commands.py"),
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
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertIn("commands", data)
        self.assertIn("summary", data)


if __name__ == "__main__":
    unittest.main()
