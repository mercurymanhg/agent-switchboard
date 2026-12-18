---
name: python
description: Writes typed, tested modern Python that fits the project packaging, lint and async setup. Use when editing Python modules, tests or pyproject, or fixing typing, asyncio or performance bugs.
---

# Python

Write typed, testable modern Python that fits the project's packaging, lint and runtime setup.

## When to use

- Writing or reviewing Python modules, packages, scripts, services or tests.
- Fixing type errors, flaky async code, slow paths, or packaging and environment problems.

## First, read the project

- `pyproject.toml`: `requires-python`, dependencies, and the `[tool.*]` tables for ruff, mypy,
  pyright and pytest. Also `setup.cfg`, `tox.ini`, `noxfile.py`, `.python-version`.
- Environment manager from the lockfile: `uv.lock` (uv), `poetry.lock` (Poetry), `pdm.lock`,
  `Pipfile.lock`, else `requirements*.txt` with a venv. Run every tool through it (`uv run`,
  `poetry run`, `.venv/bin/python -m`). Never install into the system interpreter or switch manager.
- Test layout, `conftest.py` fixtures, and the async test plugin (pytest-asyncio or anyio) with its
  mode.
- Pydantic major version (v2 `model_validate` and `model_dump`, v1 `parse_obj` and `dict`). Repo
  conventions beat this skill.

## Idioms

- Annotate every public function. `list[int]` needs 3.9+, `X | None` needs 3.10+. Accept abstract
  types from `collections.abc` (`Iterable`, `Mapping`), return concrete ones.
- `Any` disables checking: use `object` for unknown values and narrow. Ignores carry an error code,
  as in `# type: ignore[arg-type]`.
- `Protocol` for structural interfaces, `TypedDict` for JSON shapes, `Literal` and `Final` for
  constants, `assert_never` (3.11+, else `typing_extensions`) to make `match` exhaustive.
- Boundaries: validate untrusted input (HTTP, files, env, queues) with pydantic or the project's
  equivalent. Inside, use `@dataclass(frozen=True, slots=True)` (slots needs 3.10+). Do not pass raw
  dicts through layers.
- Defaults are evaluated once, at definition: `def f(xs=[])` and `def f(now=datetime.now())` are
  bugs. Default to `None` and build inside; in dataclasses use `field(default_factory=list)`.
- Closures bind late: `lambda: i` created in a loop sees the last `i`. Bind with `lambda i=i: i`.
- Catch the narrowest exception. Never bare `except:`; it swallows `KeyboardInterrupt` and
  `SystemExit`. `except Exception` only at a top-level boundary, with `logger.exception` and a
  re-raise or translation. Chain causes with `raise DomainError(...) from e`.
- `with` for files, locks, sessions and connections. `pathlib.Path` for paths. `encoding="utf-8"` on
  every text open.
- Aware datetimes only: `datetime.now(timezone.utc)`. `utcnow()` returns a naive value and is
  deprecated since 3.12.
- `subprocess.run([...], check=True, timeout=...)` with a list; no `shell=True` on interpolated
  input. SQL uses bound parameters. No `pickle`, `eval` or `yaml.load` on untrusted data.
- asyncio: one blocking call (`requests`, `time.sleep`, a sync DB driver, a CPU loop) stalls every
  task. Use async clients or `await asyncio.to_thread(fn, ...)`.
- When one awaitable fails, `asyncio.gather` raises the first error and leaves the siblings running.
  Prefer `asyncio.TaskGroup` (3.11+), which cancels them. With `return_exceptions=True`, inspect
  every result: exceptions come back as values and are otherwise silently dropped.
- Keep a reference to every `create_task` result (the loop holds only weak references) and await or
  cancel it on shutdown. Never swallow `CancelledError`; clean up and re-raise.
- Call `asyncio.run()` once, at the entry point. Bound waits with `asyncio.timeout()` (3.11+) or
  `asyncio.wait_for`.
- pytest: `tmp_path`, `monkeypatch`, `parametrize`, `pytest.raises(E, match=...)`. Patch a name
  where it is looked up, not where it is defined.

## Performance and scale

- GIL: threads speed up I/O, not CPU-bound pure Python. Use `ProcessPoolExecutor`, or push the loop
  into numpy or native code. Do not assume a free-threaded build.
- Multiprocessing pickles arguments and results: top-level functions only, and large objects are
  costly. Guard the entry point with `if __name__ == "__main__":` (spawn is the default on macOS and
  Windows). Open connections and clients per process, never before the fork.
- Bound async fan-out with `asyncio.Semaphore`. Share one HTTP client or session, not one per call.
- ORM N+1: eager-load (`selectinload` or `joinedload` in SQLAlchemy, `select_related` or
  `prefetch_related` in Django). Batch writes. Paginate or stream large result sets.

## Tooling

Prefix commands with the detected runner (`uv run`, `poetry run`).

- One test: `pytest path/test_x.py::test_name -x -q`. Also `-k <expr>`, `--lf`, `--tb=short`,
  `--durations=10`.
- Lint and format: `ruff check <path>` (add `--fix`), `ruff format <path>` (add `--check` to
  verify).
- Types: `mypy <path>` or `pyright <path>`, whichever is configured.
- Profile: `python -m cProfile -o out.prof <script>`; `python -X dev <script>` enables asyncio debug
  mode.

## Checks

- Ruff and the type checker are clean on touched files, with no new blanket ignores.
- Targeted tests pass, then the full suite once before finishing.
- No blocking call inside `async def`; every task is awaited, grouped or cancelled.
- External input in the diff is validated; no bare or silent `except`.

## Pitfalls

- Calling a coroutine without `await`: nothing runs, only a "never awaited" warning.
- `except A or B` catches only `A`; write `except (A, B)`.
- `assert` used for validation is stripped under `python -O`.
