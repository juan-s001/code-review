"""Input loading: single file, directory tree, or git diff.

Limits (kept explicit so a review never silently eats a whole repo
into a prompt): skip binaries, skip files >200 KB, cap total input at
~200,000 characters and say so in the prompt when truncated.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass

IGNORE_DIRS = {
    ".git", "__pycache__", ".venv", "venv", "node_modules", ".tox",
    "dist", "build", ".eggs", ".mypy_cache", ".pytest_cache", ".idea", ".vscode",
}
IGNORE_SUFFIXES = {".pyc", ".pyo", ".so", ".o", ".a", ".class", ".jar", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".tar", ".gz", ".lock"}
MAX_FILE_BYTES = 200_000
MAX_TOTAL_CHARS = 200_000

EXT_TO_LANG = {
    ".py": "Python", ".cpp": "C++", ".cc": "C++", ".cxx": "C++", ".h": "C++",
    ".hpp": "C++", ".c": "C", ".js": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript", ".jsx": "JavaScript", ".go": "Go", ".rs": "Rust",
    ".java": "Java", ".rb": "Ruby", ".sh": "Shell", ".md": "Markdown",
    ".yaml": "YAML", ".yml": "YAML", ".json": "JSON", ".sql": "SQL",
}


@dataclass
class CodeFile:
    path: str
    language: str
    content: str

    @property
    def line_count(self) -> int:
        return self.content.count("\n") + (1 if self.content and not self.content.endswith("\n") else 0)

    def numbered(self) -> str:
        """Content with line numbers, so the model can cite real lines."""
        return "\n".join(f"{i + 1:>5}| {line}" for i, line in enumerate(self.content.splitlines()))


def detect_language(path: str) -> str:
    return EXT_TO_LANG.get(os.path.splitext(path)[1].lower(), "unknown")


def _is_binary(path: str) -> bool:
    try:
        with open(path, "rb") as fh:
            return b"\x00" in fh.read(8192)
    except OSError:
        return True


def load_file(path: str) -> CodeFile:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"No such file: {path}")
    if os.path.getsize(path) > MAX_FILE_BYTES:
        raise ValueError(f"File too large for review (>200 KB): {path}")
    if _is_binary(path):
        raise ValueError(f"Binary file, skipping: {path}")
    with open(path, encoding="utf-8", errors="replace") as fh:
        return CodeFile(path=path, language=detect_language(path), content=fh.read())


def load_directory(root: str) -> list[CodeFile]:
    files: list[CodeFile] = []
    total = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS and not d.startswith("."))
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            if os.path.splitext(name)[1].lower() in IGNORE_SUFFIXES:
                continue
            if _is_binary(path) or os.path.getsize(path) > MAX_FILE_BYTES:
                continue
            try:
                cf = load_file(path)
            except (ValueError, OSError):
                continue
            total += len(cf.content)
            if total > MAX_TOTAL_CHARS:
                break
            files.append(cf)
        if total > MAX_TOTAL_CHARS:
            break
    if not files:
        raise ValueError(f"No reviewable files found under: {root}")
    return files


def load_diff(base: str | None = None, cwd: str | None = None) -> list[CodeFile]:
    """git diff for unstaged changes, or ``git diff <base>...HEAD``.

    The diff itself is the input: one CodeFile whose path is the diff
    spec, so line numbers refer to diff lines and the model is told so.
    """
    cmd = ["git", "diff"]
    if base:
        cmd += [f"{base}...HEAD"]
    try:
        out = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30, check=True)
    except FileNotFoundError as exc:
        raise RuntimeError("git is not installed or not on PATH.") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"git diff failed (not a git repo? bad base '{base}'?): {exc.stderr.strip()[:300]}"
        ) from exc
    if not out.stdout.strip():
        raise ValueError("Empty diff — nothing to review. Commit or stage changes first, or pass a file/dir.")
    return [CodeFile(path=f"git diff {base or '(unstaged)'}", language="diff", content=out.stdout)]


def load_target(target: str, diff_base: str | None = None) -> list[CodeFile]:
    """Dispatch: --diff flag / 'diff' target -> git diff; dir -> tree; file -> file."""
    if target == "diff" or target.startswith("diff:"):
        base = target.split(":", 1)[1] if ":" in target else diff_base
        return load_diff(base or None)
    if os.path.isdir(target):
        return load_directory(target)
    if os.path.isfile(target):
        return [load_file(target)]
    raise FileNotFoundError(f"No such file or directory: {target}")


def truncate_for_prompt(files: list[CodeFile]) -> tuple[list[CodeFile], bool]:
    """Cap total chars; returns (files, was_truncated)."""
    total = 0
    kept: list[CodeFile] = []
    for cf in files:
        if total + len(cf.content) > MAX_TOTAL_CHARS:
            remaining = MAX_TOTAL_CHARS - total
            if remaining > 500:
                kept.append(CodeFile(cf.path, cf.language, cf.content[:remaining] + "\n... [truncated]"))
            return kept, True
        kept.append(cf)
        total += len(cf.content)
    return kept, False
