"""Lightweight repository secret scan (T-SEC-004). Exit code 1 on any finding.

Usage (from backend/): uv run python -m scripts.scan_secrets
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {
    ".git",
    ".venv",
    "node_modules",
    "dist",
    "artifacts",
    "artifacts-e2e",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    "test-results",
    "playwright-report",
    "coverage",
}
SKIP_SUFFIXES = {".db", ".joblib", ".png", ".jpg", ".ico", ".woff", ".woff2", ".lock"}
PATTERNS = {
    "private key": re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    "Slack token": re.compile(r"\bxox[abpr]-[A-Za-z0-9-]{10,}\b"),
    "Anthropic/OpenAI-style key": re.compile(r"\bsk-(ant-)?[A-Za-z0-9_-]{20,}\b"),
    "generic secret assignment": re.compile(
        r"(?i)\b(api[_-]?key|secret|password|token)\b\s*[:=]\s*['\"][^'\"\s]{12,}['\"]"
    ),
}


def candidate_files() -> list[Path]:
    out = []
    for path in ROOT.rglob("*"):
        if path.is_dir() or any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix in SKIP_SUFFIXES or path.name == "package-lock.json":
            continue
        out.append(path)
    return out


def main() -> int:
    findings: list[str] = []
    for path in candidate_files():
        rel = path.relative_to(ROOT)
        if path.name == ".env" or (path.name.startswith(".env.") and path.name != ".env.example"):
            ignored = subprocess.run(["git", "check-ignore", "-q", str(rel)], cwd=ROOT, check=False)  # noqa: S603, S607
            if ignored.returncode != 0:
                findings.append(f"{rel}: .env file is not git-ignored")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError, OSError:
            continue
        for name, pattern in PATTERNS.items():
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                findings.append(f"{rel}:{line}: possible {name}")
    for f in findings:
        print(f)
    print(f"scan_secrets: {len(findings)} finding(s) in {len(candidate_files())} files")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
