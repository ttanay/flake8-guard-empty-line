# flake8-guard-empty-line

Enforce an empty line after guard clauses in Python — a port of RuboCop's
[`Layout/EmptyLineAfterGuardClause`](https://docs.rubocop.org/rubocop/cops_layout.html#layoutemptylineafterguardclause).

The package ships two things:

- a **flake8 plugin** that reports violations as `GEL001`, and
- a **`guard-empty-line` command** that fixes them automatically (flake8 itself
  can only report, not rewrite).

```python
# Bad                                  # Good
def process(user, items):              def process(user, items):
    if user is None:                       if user is None:
        raise ValueError("no user")            raise ValueError("no user")
    if not items:                          if not items:
        return []                              return []
    total = 0
    for item in items:                     total = 0
        if item.skip:                      for item in items:
            continue                           if item.skip:
        total += item.value                        continue
    return total
                                               total += item.value
                                           return total
```

A blank line after early exits visually separates "validate the inputs" from
"do the work", making the happy path easier to scan.

## Requirements

- Python 3.8+
- flake8 5+

## Installation

```console
pip install flake8-guard-empty-line
```

Until a release is published on PyPI, install it straight from the repository:

```console
pip install git+https://github.com/<owner>/flake8-guard-empty-line
```

Check that flake8 picked up the plugin:

```console
$ flake8 --version
7.1.0 (flake8-guard-empty-line: 0.1.0, mccabe: 0.7.0, pycodestyle: 2.12.0, pyflakes: 3.2.0) ...
```

## Adding it to your project

### 1. Add the dependency

Add `flake8-guard-empty-line` wherever your project lists dev dependencies, for
example:

```toml
# pyproject.toml (PEP 735 dependency groups / uv)
[dependency-groups]
dev = ["flake8", "flake8-guard-empty-line"]
```

```text
# requirements-dev.txt
flake8
flake8-guard-empty-line
```

```console
# Poetry
poetry add --group dev flake8-guard-empty-line
```

### 2. Enable the rule in flake8

flake8 enables installed plugins by default, so `GEL001` is reported with no
configuration. If your config restricts checks with `select`, add the `GEL`
prefix with `extend-select`:

```ini
# .flake8, setup.cfg or tox.ini
[flake8]
extend-select = GEL
```

Then run flake8 as usual:

```console
$ flake8 .
app/users.py:4:5: GEL001 Add an empty line after guard clause.
```

### 3. Fix existing code

Run the fixer once over your codebase to clear existing violations:

```console
guard-empty-line .
```

| Command                          | Effect                                              |
| -------------------------------- | --------------------------------------------------- |
| `guard-empty-line PATH...`       | Fix files in place (directories are searched for `*.py`) |
| `guard-empty-line --check PATH...` | Don't write; list files that would change          |
| `guard-empty-line --diff PATH...`  | Don't write; print a unified diff                   |

Exit codes: `0` nothing to change, `1` files were (or would be) changed,
`2` a file could not be read or parsed.

The fixer only ever inserts blank lines, keeps each file's encoding and line
endings, and is idempotent.

### 4. Run it automatically with pre-commit

Add both the fixer and the flake8 check to `.pre-commit-config.yaml`:

```yaml
repos:
  # Fix: insert the missing blank lines
  - repo: https://github.com/<owner>/flake8-guard-empty-line
    rev: v0.1.0
    hooks:
      - id: guard-empty-line

  # Lint: report anything left over
  - repo: https://github.com/PyCQA/flake8
    rev: 7.1.0
    hooks:
      - id: flake8
        additional_dependencies: [flake8-guard-empty-line==0.1.0]
```

If you also use black or ruff format, list `guard-empty-line` **before** them.
Both formatters keep a single blank line inside a function body, so they will
not undo the fix.

### 5. Enforce it in CI

```yaml
# GitHub Actions
- run: pip install flake8 flake8-guard-empty-line
- run: flake8 .
# or, to only check this rule:
- run: guard-empty-line --check .
```

## Rule details

### What counts as a guard clause

An `if` statement with **no `elif`/`else`** whose body is **exactly one**
`return`, `raise`, `continue` or `break`. Both block and one-line forms count:

```python
if not user:
    return None

if not user: return None
```

These are **not** guard clauses:

```python
if not user:        # has an else branch
    return None
else:
    log(user)

if not user:        # body does more than exit
    log("missing")
    return None
```

### When a blank line is not required

- **The guard is the last statement in its block** (the equivalent of Ruby's
  `end`):

  ```python
  for item in items:
      if item.skip:
          continue
  print("done")
  ```

- **The next statement is also a guard clause.** Consecutive guards form one
  group; only the last needs a blank line after it:

  ```python
  if a is None:
      return
  if b is None:
      return

  work(a, b)
  ```

### Comments

A comment directly after a guard is flagged. The fixer puts the blank line
between the guard and the comment, so the comment stays with the code it
describes:

```python
if not user:
    return

# Load the profile
profile = load(user)
```

### Multi-line guards

The violation is reported on the guard's **last** line, and the blank line is
inserted after it:

```python
if (
    user is None
    or user.disabled
):
    raise PermissionError(
        "inactive user"
    )             # <- GEL001 reported here

do_work()
```

## Suppressing the rule

Ignore it for whole files or the whole project with flake8's standard options:

```ini
[flake8]
per-file-ignores =
    tests/*: GEL001
```

A `# noqa: GEL001` comment on the guard's last line silences flake8 for that
guard. Note that the `guard-empty-line` fixer does **not** read `noqa`
comments; exclude such files from the fixer (for example with pre-commit's
`exclude:`) if you rely on inline suppression.

## Error codes

| Code     | Message                              |
| -------- | ------------------------------------ |
| `GEL001` | Add an empty line after guard clause. |

## Development

```console
python -m venv .venv
.venv/bin/pip install -e '.[test]'
.venv/bin/pytest
```

The detection logic lives in `src/flake8_guard_empty_line/core.py` and is
shared by the flake8 plugin (`__init__.py`) and the fixer (`fixer.py`), so
both always agree on what a violation is.
