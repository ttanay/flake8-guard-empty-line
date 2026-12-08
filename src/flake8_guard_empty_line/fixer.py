"""Autofixer: insert an empty line after guard clauses.

flake8 is report-only, so formatting is done by this separate command::

    guard-empty-line [--check] [--diff] PATH [PATH ...]

Exit status is 1 if any file was (or, with ``--check``/``--diff``, would be)
changed, so it works as a pre-commit hook.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import sys
import tokenize
from pathlib import Path
from typing import Iterable, Sequence

from .core import find_violations


def fix_source(source: str) -> str:
    """Return ``source`` with an empty line inserted after each guard clause."""
    lines = source.splitlines(keepends=True)
    violations = find_violations(ast.parse(source), lines)
    if not violations:
        return source

    newline = _detect_newline(lines)
    # Insert bottom-up so earlier line numbers stay valid.
    for violation in reversed(violations):
        lines.insert(violation.lineno, newline)
    return "".join(lines)


def _detect_newline(lines: Sequence[str]) -> str:
    for line in lines:
        if line.endswith("\r\n"):
            return "\r\n"
        if line.endswith("\n"):
            return "\n"
    return "\n"


def _iter_python_files(paths: Iterable[str]) -> Iterable[Path]:
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            yield from sorted(p for p in path.rglob("*.py") if p.is_file())
        else:
            yield path


def _read(path: Path) -> tuple[str, str]:
    """Read a file honouring its PEP 263 encoding; return (source, encoding)."""
    with open(path, "rb") as f:
        encoding, _ = tokenize.detect_encoding(f.readline)
    with open(path, encoding=encoding, newline="") as f:
        return f.read(), encoding


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="guard-empty-line",
        description="Insert an empty line after guard clauses (fixes GEL001).",
    )
    parser.add_argument("paths", nargs="+", help="files or directories")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="don't write, only report files"
    )
    mode.add_argument("--diff", action="store_true", help="print a unified diff")
    args = parser.parse_args(argv)

    changed = 0
    errors = 0
    for path in _iter_python_files(args.paths):
        try:
            source, encoding = _read(path)
            fixed = fix_source(source)
        except (OSError, SyntaxError, UnicodeDecodeError) as exc:
            print(f"error: {path}: {exc}", file=sys.stderr)
            errors += 1
            continue
        if fixed == source:
            continue
        changed += 1
        if args.diff:
            sys.stdout.writelines(
                difflib.unified_diff(
                    source.splitlines(keepends=True),
                    fixed.splitlines(keepends=True),
                    fromfile=str(path),
                    tofile=str(path),
                )
            )
        elif args.check:
            print(f"would fix {path}")
        else:
            with open(path, "w", encoding=encoding, newline="") as f:
                f.write(fixed)
            print(f"fixed {path}")

    if errors:
        return 2
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
