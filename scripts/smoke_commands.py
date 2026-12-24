#!/usr/bin/env python3
"""Extract, classify, and optionally run commands documented in Markdown.

Reads fenced shell blocks from AGENTS.md, README.md and docs/**/*.md, tracks
`cd` lines inside each block, classifies commands, and optionally executes only
categories explicitly requested by the user.

Safety model:
- No command runs by default.
- `--run-safe` runs only known read-only flags (for example `pytest
  --collect-only`, `npx tsc --noEmit`), never `info`, `test`, `setup`, `server`,
  `dangerous`, or unclassified commands.
- `--run-info` is separate because info includes file readers.
- `dangerous` requires `--allow-dangerous`; `unknown` requires
  `--allow-unknown` because unclassified commands may mutate state.
- Working directories are confined to the repository root.
- Execution uses an explicit argv and shell adapter, never `shell=True`.

Usage:
    python smoke_commands.py --root .
    python smoke_commands.py --root . --run-safe
    python smoke_commands.py --root . --run-info
    python smoke_commands.py --root . --run test --timeout 60
    python smoke_commands.py --root . --json
"""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from agent_context import repo_scope  # noqa: E402


def configure_stdio() -> None:
    """Keep non-ASCII repository content from crashing output."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError, ValueError):
            pass


configure_stdio()

SHELL_LANGS = {"bash", "sh", "zsh", "shell", "console", "powershell", "ps1", "pwsh", "cmd", "bat"}
SHELL_KINDS = {
    "bash": "bash", "sh": "bash", "zsh": "bash", "shell": "bash", "console": "bash",
    "powershell": "powershell", "ps1": "powershell", "pwsh": "powershell",
    "cmd": "cmd", "bat": "cmd",
}
FENCE_RE = re.compile(r"^\s*(```|~~~)\s*([A-Za-z0-9_+.-]*)")
SKIP_DIRS = repo_scope.DEFAULT_SKIP_DIRS
PLACEHOLDER_RE = re.compile(r"(<[^>]+>|\{[^}]+\}|\.\.\.|YOUR_|your-|example\.com)")
INLINE_PYTHON_RE = re.compile(r"\bpython(?:3|\.exe)?\s+-c\b", re.IGNORECASE)
GRADLEW_RE = re.compile(r"(?:^|[/\\])gradlew(?:\.bat)?\b", re.IGNORECASE)
SCRIPT_SETUP_RE = re.compile(r"(?:^|[/\\])(?:setup|install|bootstrap|provision)\.sh\b", re.IGNORECASE)
SCRIPT_SERVER_RE = re.compile(r"(?:^|[/\\])(?:run|start|serve|dev)\.sh\b", re.IGNORECASE)
SETUP = (
    "python -m venv", "python3 -m venv", "py -m venv",
    "pip install", "python -m pip install", "python3 -m pip install",
    "poetry install", "uv sync", "pipenv install",
    "npm install", "npm ci", "pnpm install", "yarn install",
    "bundle install", "composer install", "go mod download",
    "cargo fetch", "dotnet restore",
    "choco install", "winget install", "scoop install", "brew install",
    "apt-get install", "apt install", "dnf install", "pacman -s", "apk add",
)

DANGEROUS = (
    "rm ", "rmdir", "del ", "erase ", "format ", "mkfs", "dd if=",
    "drop database", "drop table", "truncate ", "delete from",
    "git push", "git reset", "git clean", "git rebase",
    "npm publish", "pnpm publish", "yarn publish", "cargo publish", "twine upload",
    "build:backend", "deploy", "systemctl", "sudo ", "su ",
    "docker compose down", "docker system prune", "kubectl delete",
    "terraform apply", "terraform destroy", "helm uninstall",
    "fly deploy", "vercel --prod", "netlify deploy",
    "aws ", "gcloud ", "az ", "psql ", "mysql ",
    "createdb ", "dropdb ", "pg_ctl ", "initdb ",
)
SERVICE_CMD_RE = re.compile(
    r"(?:^|[;&|]\s*)service\s+[A-Za-z0-9_.-]+", re.IGNORECASE
)
SECRET_READ_RE = re.compile(
    r"^(?:cat|type|head|tail|less|more|get-content|gc)\s+.*"
    r"(?:\.env(?:\b|\.)|id_rsa|id_ed25519|\.pem\b|\.key\b|secret|credential|token)",
    re.IGNORECASE,
)
# Only known read-only tools/flags are "safe". Generic `--help` after an
# arbitrary script is intentionally NOT safe (e.g. `python script.py --help`).
SAFE_PATTERNS = (
    re.compile(
        r"^(?:(?:python(?:3|\.exe)?|py(?:\.exe)?)\s+-m\s+)?pytest\b"
        r".*\s--(?:collect-only|help|version)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"^(?:(?:python(?:3|\.exe)?|py(?:\.exe)?)\s+-m\s+)?(?:unittest)\b"
        r".*\s--help\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"^(?:npx\s+)?tsc\b.*\s--(?:noEmit|showConfig|help|version)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"^(?:npx\s+)?(?:eslint|ruff|mypy|vitest|jest)\b"
        r".*\s--(?:help|version|list|list-tests|listTests)\b",
        re.IGNORECASE,
    ),
    re.compile(r"^npx\s+playwright\s+test\b.*\s--list\b", re.IGNORECASE),
)
SERVER = (
    "uvicorn", "gunicorn", "flask run", "runserver", "npm run dev",
    "npm run start", "pnpm dev", "pnpm start", "yarn dev", "yarn start",
    "vite", "next dev", "nuxt dev", "nodemon", "go run", "cargo run",
    "dotnet run", "rails server", "php -s", "docker compose up",
)
TEST = (
    "pytest", "vitest", "jest", "playwright test", "cypress ", "go test",
    "cargo test", "dotnet test", "mvn test", "gradle test", "npm test",
    "npm run test", "pnpm test", "yarn test", "rspec", "phpunit", "ruby -itest",
)
INFO = (
    "pwd", "ls", "cat ", "type ", "git status", "git log", "git diff", "git branch",
    "node --version", "python --version", "python3 --version", "npm --version",
    "pnpm --version", "yarn --version", "go version", "cargo --version",
    "dotnet --version", "java -version", "php --version", "ruby --version",
)
BUILD = (
    "npm run build", "pnpm build", "pnpm run build", "yarn build",
    "vite build", "next build", "nuxt build", "go build", "cargo build",
    "dotnet build", "mvn package", "mvn verify", "docker build",
)
DOCKER_RE = re.compile(r"^docker(\s+compose)?\b", re.IGNORECASE)
DOCKER_READONLY = (
    "compose ps", "compose logs", "compose config", "compose images",
    "compose top", "compose version", "docker ps", "docker logs",
    "docker images", "docker version", "docker info", "docker inspect",
    "docker stats",
)
FRAGMENT_RE = re.compile(
    r"^(?:build|push|pull|up|down|logs|exec|ps|config|restart|stop|start"
    r"|images|top|version|rm)(?:\s+-{1,2}[A-Za-z0-9-]+)*$",
    re.IGNORECASE,
)
EXECUTABLE_CATEGORIES = {
    "safe", "info", "test", "setup", "server", "build", "dangerous", "unknown",
}


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def rel(path: Path, root: Path) -> str:
    return repo_scope.rel_posix(path, root)


def collect_markdown(root: Path, config: dict[str, Any] | None = None) -> list[Path]:
    config = config or {}
    skip_dirs = set(SKIP_DIRS) | set(config.get("exclude_dirs") or [])
    exclude_globs = list(config.get("exclude") or [])
    files: list[Path] = []
    for path in repo_scope.iter_files(
        root,
        skip_dirs=skip_dirs,
        allowed_hidden=repo_scope.ALLOWED_HIDDEN_DIRS,
        exclude_globs=exclude_globs,
        auto_worktrees=bool(config.get("auto_exclude_worktrees", True)),
    ):
        name = path.name
        relative = rel(path, root)
        if name in {"AGENTS.md", "README.md"} or (
            "docs" in Path(relative).parts and path.suffix.lower() in {".md", ".mdx"}
        ):
            files.append(path)
    return files


def normalize_cwd(current: str, target: str) -> str:
    target = target.strip().strip('"').strip("'")
    if target.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", target):
        return target
    joined = posixpath.normpath(posixpath.join(current or ".", target.replace("\\", "/")))
    return "" if joined == "." else joined


def cwd_escapes(cwd: str) -> bool:
    if cwd in {"", "."}:
        return False
    if cwd.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", cwd):
        return True
    normalized = posixpath.normpath(cwd.replace("\\", "/"))
    return normalized == ".." or normalized.startswith("../")


def resolve_cwd(root: Path, cwd: str) -> Path | None:
    if cwd_escapes(cwd) or has_shell_operator(cwd):
        return None
    try:
        resolved = (root / cwd).resolve()
        resolved.relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    return resolved


def extract(path: Path, root: Path) -> list[dict[str, Any]]:
    commands: list[dict[str, Any]] = []
    in_fence = False
    lang = ""
    cwd = ""

    for number, line in enumerate(read_text(path).splitlines(), 1):
        fence = FENCE_RE.match(line)
        if fence:
            if not in_fence:
                in_fence = True
                lang = fence.group(2).lower()
                cwd = ""
            else:
                in_fence = False
                lang = ""
            continue
        if not in_fence or lang not in SHELL_LANGS:
            continue

        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.endswith("\\"):
            continue
        if stripped.startswith(("$ ", "> ", "PS> ")):
            stripped = re.sub(r"^(?:\$|>|PS>)\s+", "", stripped)

        if stripped.startswith("cd "):
            cwd = normalize_cwd(cwd, stripped[3:])
            continue
        if not stripped:
            continue

        commands.append({
            "file": rel(path, root),
            "line": number,
            "cwd": cwd or ".",
            "shell": SHELL_KINDS.get(lang, "bash"),
            "command": stripped,
        })
    return commands


def strip_shell_comment(command: str) -> str:
    """Drop an unquoted shell comment without touching quoted arguments."""
    quote = ""
    escaped = False
    for index, char in enumerate(command):
        if escaped:
            escaped = False
        elif char == "\\" and quote != "'":
            escaped = True
        elif quote:
            if char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
        elif char == "#" and (index == 0 or command[index - 1].isspace()):
            return command[:index].rstrip()
    return command.rstrip()


def has_shell_operator(command: str) -> bool:
    """Detect unquoted shell operators without splitting quoted arguments."""
    command = strip_shell_comment(command)
    quote = ""
    escaped = False
    index = 0
    while index < len(command):
        char = command[index]
        if escaped:
            escaped = False
        elif char == "\\" and quote != "'":
            escaped = True
        elif quote:
            if char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
        elif command.startswith(("&&", "||", "$(", "`"), index) or char in ";|<>":
            return True
        index += 1
    return False


def classify(item: dict[str, Any], root: Path | None = None) -> tuple[str, str]:
    command = item["command"]
    clean = strip_shell_comment(command)
    lower = clean.lower()
    cwd = item["cwd"]

    if cwd_escapes(cwd) or has_shell_operator(cwd):
        return "skip", "working directory outside repository"
    if root is not None and resolve_cwd(root, cwd) is None:
        return "skip", "working directory outside repository"
    if has_shell_operator(clean):
        return "skip", "compound command or shell operator"
    if PLACEHOLDER_RE.search(clean):
        return "template", "contains a placeholder"
    if DOCKER_RE.match(clean):
        if any(token in lower for token in DOCKER_READONLY):
            return "info", "read-only docker query"
        return "dangerous", "docker command changes containers or host state"
    if FRAGMENT_RE.match(clean):
        return "skip", "fragment of a multi-line command block"
    if SECRET_READ_RE.search(clean):
        return "skip", "may read secret material"
    if any(token in lower for token in DANGEROUS):
        if "systemctl" in lower and any(
            word in lower for word in ("status", "is-active", "list-units", "cat")
        ):
            return "info", "read-only systemctl query"
        return "dangerous", "mutating or destructive command"
    if SERVICE_CMD_RE.search(clean):
        return "dangerous", "mutates a system service"
    if INLINE_PYTHON_RE.search(clean):
        return "skip", "inline Python code"
    if SCRIPT_SETUP_RE.search(clean):
        return "setup", "runs an install/setup script"
    if SCRIPT_SERVER_RE.search(clean):
        return "server", "runs a long-running start script"
    if any(token in lower for token in SETUP):
        return "setup", "installs dependencies or creates an environment"
    if any(pattern.search(clean) for pattern in SAFE_PATTERNS):
        return "safe", "known read-only flag"
    if GRADLEW_RE.search(clean):
        if "test" in lower:
            return "test", "Gradle test task"
        return "build", "Gradle build/quality task"
    if any(token in lower for token in TEST):
        return "test", "test command"
    if any(token in lower for token in SERVER):
        return "server", "starts a long-running server"
    if any(token in lower for token in BUILD):
        return "build", "build command"
    if lower.startswith(INFO) or any(lower.startswith(token + " ") for token in INFO):
        return "info", "read-only information command"
    return "unknown", "not classified"


def build_argv(command: str, shell_kind: str) -> list[str]:
    if shell_kind == "powershell":
        executable = shutil.which("pwsh") or shutil.which("powershell")
        if not executable:
            raise FileNotFoundError("PowerShell is not available")
        return [executable, "-NoProfile", "-NonInteractive", "-Command", command]
    if shell_kind == "cmd":
        executable = shutil.which("cmd") or shutil.which("cmd.exe")
        if not executable:
            raise FileNotFoundError("cmd.exe is not available")
        return [executable, "/d", "/s", "/c", command]
    if sys.platform == "win32":
        executable = shutil.which("bash") or shutil.which("sh")
        if not executable:
            raise FileNotFoundError("bash/sh is not available on this host")
        return [executable, "-c", command]
    executable = shutil.which("sh") or "/bin/sh"
    return [executable, "-c", command]


def run_one(item: dict[str, Any], root: Path, timeout: int) -> None:
    cwd = resolve_cwd(root, item["cwd"])
    started = time.monotonic()
    if cwd is None:
        item["status"] = "error"
        item["exit_code"] = None
        item["output"] = "working directory is outside the repository root"
        item["seconds"] = round(time.monotonic() - started, 2)
        return
    if not cwd.is_dir():
        item["status"] = "error"
        item["exit_code"] = None
        item["output"] = f"working directory does not exist: {item['cwd']}"
        item["seconds"] = round(time.monotonic() - started, 2)
        return
    try:
        argv = build_argv(item["command"], item.get("shell", "bash"))
        result = subprocess.run(
            argv,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            shell=False,
        )
        item["exit_code"] = result.returncode
        output = (result.stdout or "") + (result.stderr or "")
        item["output"] = output.strip()[-1500:]
        item["status"] = "pass" if result.returncode == 0 else "fail"
    except subprocess.TimeoutExpired:
        item["status"] = "timeout"
        item["exit_code"] = None
        item["output"] = f"timed out after {timeout}s"
    except (OSError, FileNotFoundError) as exc:
        item["status"] = "error"
        item["exit_code"] = None
        item["output"] = str(exc)
    item["seconds"] = round(time.monotonic() - started, 2)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root (default: .)")
    parser.add_argument("--run-safe", action="store_true", help="run only known safe commands (never info/test/dangerous)")
    parser.add_argument("--run-info", action="store_true", help="also run read-only info commands (may read files; review first)")
    parser.add_argument("--run-tests", action="store_true", help="also run test commands")
    parser.add_argument("--run", help="comma-separated categories to run, e.g. safe,info,test")
    parser.add_argument("--allow-dangerous", action="store_true", help="required to explicitly run the dangerous category")
    parser.add_argument("--allow-unknown", action="store_true", help="required to explicitly run the unclassified unknown category")
    parser.add_argument("--timeout", type=int, default=20, help="seconds per command (default: 20)")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--quiet", action="store_true", help="only show failures")
    parser.add_argument("--max-commands", type=int, default=300, help="stop after N commands")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 2

    categories: set[str] = set()
    if args.run_safe:
        categories.add("safe")
    if args.run_info:
        categories.add("info")
    if args.run_tests:
        categories.add("test")
    if args.run:
        requested = [part.strip() for part in args.run.split(",") if part.strip()]
        invalid = sorted(set(requested) - EXECUTABLE_CATEGORIES)
        if invalid:
            print(
                f"error: unknown category {', '.join(invalid)}; choose from "
                + ", ".join(sorted(EXECUTABLE_CATEGORIES)),
                file=sys.stderr,
            )
            return 2
        categories.update(requested)
    if "dangerous" in categories and not args.allow_dangerous:
        print("error: refusing dangerous category without --allow-dangerous", file=sys.stderr)
        return 2
    if "unknown" in categories and not args.allow_unknown:
        print("error: refusing unclassified category without --allow-unknown", file=sys.stderr)
        return 2

    config = repo_scope.load_agent_docs_config(root)
    items: list[dict[str, Any]] = []
    for path in collect_markdown(root, config):
        items.extend(extract(path, root))
        if len(items) >= args.max_commands:
            break
    items = items[: args.max_commands]

    for item in items:
        category, reason = classify(item, root)
        item["category"] = category
        item["reason"] = reason

    if categories:
        for item in items:
            if item["category"] in categories:
                run_one(item, root, args.timeout)

    if args.json:
        print(json.dumps({
            "schema": "agent-context-smoke/v1",
            "root": str(root),
            "commands": items,
            "summary": {
                "total": len(items),
                "by_category": {
                    category: sum(1 for item in items if item["category"] == category)
                    for category in sorted({item["category"] for item in items})
                },
                "executed": sum(1 for item in items if "status" in item),
                "failed": sum(
                    1 for item in items
                    if item.get("status") in {"fail", "timeout", "error"}
                ),
            },
        }, indent=2, ensure_ascii=False))
    else:
        print("Command smoke check")
        print(f"root: {root}")
        print(f"commands: {len(items)} | executed: {sum(1 for item in items if 'status' in item)}")
        counts: dict[str, int] = {}
        for item in items:
            counts[item["category"]] = counts.get(item["category"], 0) + 1
        print("categories: " + ", ".join(f"{key}={value}" for key, value in sorted(counts.items())))
        print("")
        for index, item in enumerate(items, 1):
            if args.quiet and item.get("status") not in {"fail", "timeout", "error"}:
                continue
            location = f"{item['file']}:{item['line']}"
            shell = f", {item['shell']}" if item.get("shell") else ""
            print(f"{index:>3}. [{item['category']}] {location} (cwd: {item['cwd']}{shell})")
            print(f"     {item['command']}")
            print(f"     {item['reason']}")
            if "status" in item:
                print(
                    f"     -> {item['status']} (exit {item['exit_code']}, "
                    f"{item['seconds']}s)"
                )
                if item.get("output"):
                    for line in item["output"].splitlines()[:8]:
                        print(f"        {line}")
            print("")

    if not categories and not args.json:
        print("No commands were executed. Use --run-safe (safe only), --run-info, or --run <categories>.")

    failed = any(item.get("status") in {"fail", "timeout", "error"} for item in items)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
