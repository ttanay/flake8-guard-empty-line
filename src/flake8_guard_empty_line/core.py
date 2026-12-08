"""Detection logic shared by the flake8 plugin and the fixer.

A *guard clause* is an ``if`` statement with no ``elif``/``else`` whose body is
exactly one jump statement (``return``, ``raise``, ``continue`` or ``break``)::

    if not user:
        return None

This mirrors RuboCop's ``Layout/EmptyLineAfterGuardClause``: a guard clause
must be followed by an empty line, unless

* it is the last statement of its block (Ruby: followed by ``end``), or
* the next statement is itself a guard clause (consecutive guards are grouped).
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Iterator, Sequence

JUMP_STATEMENTS = (ast.Return, ast.Raise, ast.Continue, ast.Break)

MESSAGE = "GEL001 Add an empty line after guard clause."


@dataclass(frozen=True)
class Violation:
    lineno: int  # 1-based line on which the guard clause ends
    col_offset: int  # column where the guard clause starts


def is_guard_clause(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.If)
        and not node.orelse
        and len(node.body) == 1
        and isinstance(node.body[0], JUMP_STATEMENTS)
    )


def _statement_blocks(tree: ast.AST) -> Iterator[list[ast.stmt]]:
    """Yield every list of sibling statements in the tree."""
    for node in ast.walk(tree):
        for value in vars(node).values():
            if isinstance(value, list) and value and isinstance(value[0], ast.stmt):
                yield value


def find_violations(tree: ast.AST, lines: Sequence[str]) -> list[Violation]:
    """Return guard clauses not followed by an empty line.

    ``lines`` are the physical lines of the source (with or without newlines).
    """
    violations = []
    for block in _statement_blocks(tree):
        for current, following in zip(block, block[1:]):
            if not is_guard_clause(current):
                continue
            if is_guard_clause(following):
                continue
            end = current.end_lineno  # 1-based
            assert end is not None
            # `end` as a 0-based index is the line right after the guard.
            if end < len(lines) and lines[end].strip() == "":
                continue
            violations.append(Violation(end, current.col_offset))
    violations.sort(key=lambda v: v.lineno)
    return violations
