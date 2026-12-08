import ast
import textwrap

import pytest

from flake8_guard_empty_line import GuardClauseEmptyLineChecker
from flake8_guard_empty_line.fixer import fix_source, main


def lint(src):
    src = textwrap.dedent(src)
    lines = src.splitlines(keepends=True)
    checker = GuardClauseEmptyLineChecker(ast.parse(src), lines)
    return [(line, col) for line, col, _msg, _type in checker.run()]


@pytest.mark.parametrize("jump", ["return", "return x", "raise ValueError", "continue", "break"])
def test_flags_each_jump_kind(jump):
    src = f"""
    for x in y:
        if x:
            {jump}
        foo()
    """
    assert lint(src) == [(4, 4)]


def test_one_line_guard():
    assert lint("def f(x):\n    if x: return\n    foo()\n") == [(2, 4)]


def test_ok_with_empty_line():
    assert lint("def f(x):\n    if x:\n        return\n\n    foo()\n") == []


def test_ok_when_last_in_block():
    src = """
    def f(x):
        if x:
            return
    foo()
    """
    assert lint(src) == []


def test_consecutive_guards_only_last_flagged():
    src = """
    def f(a, b):
        if a:
            return
        if b:
            raise X
        foo()
    """
    assert lint(src) == [(6, 4)]


def test_consecutive_guards_ok_with_trailing_blank():
    src = """
    def f(a, b):
        if a: return
        if b: return

        foo()
    """
    assert lint(src) == []


@pytest.mark.parametrize(
    "src",
    [
        # has else -> not a guard
        "if a:\n    return\nelse:\n    pass\nfoo()\n",
        # body does more than jump -> not a guard
        "if a:\n    log()\n    return\nfoo()\n",
        # plain if
        "if a:\n    foo()\nbar()\n",
    ],
)
def test_not_guard_clauses(src):
    assert lint(src) == []


def test_comment_directly_after_guard_is_flagged():
    src = """
    def f(a):
        if a:
            return
        # explain
        foo()
    """
    assert lint(src) == [(4, 4)]


def test_multiline_guard_reports_end_line():
    src = """
    def f(a):
        if (
            a
        ):
            raise ValueError(
                "x"
            )
        foo()
    """
    assert lint(src) == [(8, 4)]


def test_nested_blocks():
    src = """
    def f(a):
        try:
            if a:
                return
            foo()
        except E:
            if a:
                return
            bar()
        finally:
            pass
    """
    assert lint(src) == [(5, 8), (9, 8)]


def test_fix_source():
    src = textwrap.dedent(
        """\
        def f(a, b):
            if a:
                return
            if b: raise X
            # comment
            foo()
            for i in a:
                if i: continue
                bar()
        """
    )
    expected = textwrap.dedent(
        """\
        def f(a, b):
            if a:
                return
            if b: raise X

            # comment
            foo()
            for i in a:
                if i: continue

                bar()
        """
    )
    fixed = fix_source(src)
    assert fixed == expected
    assert fix_source(fixed) == fixed  # idempotent
    assert lint(fixed) == []


def test_fix_preserves_crlf():
    src = "def f(a):\r\n    if a: return\r\n    foo()\r\n"
    assert fix_source(src) == "def f(a):\r\n    if a: return\r\n\r\n    foo()\r\n"


def test_cli(tmp_path, capsys):
    bad = tmp_path / "bad.py"
    bad.write_text("def f(a):\n    if a: return\n    foo()\n")
    good = tmp_path / "good.py"
    good.write_text("x = 1\n")

    assert main(["--check", str(tmp_path)]) == 1
    assert "would fix" in capsys.readouterr().out
    assert main([str(tmp_path)]) == 1
    assert bad.read_text() == "def f(a):\n    if a: return\n\n    foo()\n"
    assert main([str(tmp_path)]) == 0
