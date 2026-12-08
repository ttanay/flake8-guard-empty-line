"""flake8 plugin: require an empty line after guard clauses (GEL001)."""

from __future__ import annotations

import ast
from typing import Any, Generator, Sequence

from .core import MESSAGE, find_violations

__version__ = "0.1.0"


class GuardClauseEmptyLineChecker:
    name = "flake8-guard-empty-line"
    version = __version__

    def __init__(self, tree: ast.AST, lines: Sequence[str]) -> None:
        self.tree = tree
        self.lines = lines

    def run(self) -> Generator[tuple[int, int, str, type[Any]], None, None]:
        for violation in find_violations(self.tree, self.lines):
            yield violation.lineno, violation.col_offset, MESSAGE, type(self)
