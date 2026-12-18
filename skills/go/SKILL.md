---
name: go
description: Writes idiomatic Go with correct error wrapping, context propagation and goroutine lifetimes. Use when editing Go code or tests, or debugging races, leaks, deadlocks or allocation-heavy paths.
---

# Go

Write idiomatic Go whose errors, goroutines and contexts behave correctly under production load.

## When to use

- Writing or reviewing Go packages, services, CLIs or tests.
- Debugging goroutine leaks, data races, deadlocks, error handling or allocation-heavy paths.

## First, read the project

- `go.mod`: the `go` directive (it gates language semantics and stdlib APIs), module path,
  dependencies. Also `go.work`, `vendor/`, build tags, and `Makefile` or task runner targets.
- `.golangci.yml` (or `.yaml`, `.toml`): the enabled linters are the house rules.
- Files marked `// Code generated ... DO NOT EDIT.`: change the generator input and rerun
  `go generate`.
- Existing choices for logging (`log/slog`, zap, zerolog), test helpers (stdlib, testify, go-cmp),
  error sentinels and package layout. Do not add a second one. Repo conventions beat this skill.

## Idioms

- Wrap with what this function was doing: `fmt.Errorf("load user %d: %w", id, err)`. Lowercase, no
  trailing punctuation, no "failed to" chains. `%w` exposes the cause as API; use `%v` to hide it.
- Compare with `errors.Is(err, ErrNotFound)`, extract with `errors.As(err, &target)`. Never `==` on
  an error that may be wrapped, never match on `err.Error()` text.
- Handle an error once: return it or log it, not both. Never discard one with `_` silently. Check
  `Close` on anything written to. `errors.Join` (1.20+) combines several. No `panic` in library
  code.
- `ctx context.Context` is the first parameter and reaches all I/O (`http.NewRequestWithContext`,
  `QueryContext`). Never store it in a struct, never pass nil. `defer cancel()` right after every
  `WithCancel` or `WithTimeout`. Context values only for request-scoped data, under an unexported
  key type.
- Every `go` statement has an owner that knows how it stops and waits for it. No fire-and-forget in
  handlers or libraries. An unrecovered panic in any goroutine kills the process.
- Leak shapes: a send on an unbuffered channel after the receiver timed out (buffer it by 1), a
  receive from a channel nobody closes, a `select` without a `<-ctx.Done()` case.
- `errgroup.WithContext` for fan-out: use the derived ctx inside, `g.SetLimit(n)` to bound it;
  `g.Wait()` returns the first error. `wg.Add` goes before `go`, never inside the goroutine.
- Channels transfer ownership and signal; a mutex guards state. Only the sender closes. Closing
  twice or sending on a closed channel panics. A nil channel blocks forever.
- `defer mu.Unlock()` directly after `Lock`. Never copy a struct holding a mutex. No I/O under a
  lock. Concurrent map writes are a fatal, unrecoverable error. Counters use `atomic.Int64`.
- `defer` in a loop runs at function return, so files, rows and locks pile up; extract the body into
  a function. Arguments of a deferred call are evaluated at the `defer` statement.
- Loop variables are per-iteration only with `go 1.22` or later in `go.mod`; below that, copy
  (`v := v`) before capturing in a closure or goroutine. `range` yields copies; mutate through the
  index.
- Nil interface trap: an interface holding a typed nil pointer is not nil. `var e *MyErr; return e`
  returns a non-nil `error`. Return a literal `nil`.
- Slices alias: `append` may write into the caller's backing array, and a small sub-slice pins a
  large array. Use `s[lo:hi:hi]` or `slices.Clone` before handing out or storing a slice.
- Define interfaces at the consumer, keep them small, return concrete types. No interface for a
  single implementation.
- HTTP: `http.DefaultClient` has no timeout; set `Client.Timeout`. Always close `resp.Body`. Servers
  set `ReadHeaderTimeout`. SQL: `defer rows.Close()` and check `rows.Err()`.
- Tests: table-driven with `t.Run(tc.name, ...)`, `t.Helper()` in helpers, `t.Cleanup`,
  `t.TempDir()`. Call `t.Fatal` only from the test goroutine. No sleeps for synchronisation.

## Performance and scale

- Profile first, then fix the top entry. Preallocate with `make([]T, 0, n)`, build strings with
  `strings.Builder`, prefer `strconv` to `fmt.Sprintf` in hot paths.
- Allocation drives GC cost: fewer pointers in hot structs, reused buffers; `go build -gcflags=-m`
  shows what escapes to the heap.
- Bound every fan-out (errgroup limit, worker pool, semaphore). A goroutine per item exhausts
  memory, file descriptors and downstream services.
- `sql.DB` is a pool: set `SetMaxOpenConns`, `SetMaxIdleConns` and `SetConnMaxLifetime`.
- Containers: set `GOMEMLIMIT` (1.19+) below the memory limit. Before Go 1.25 `GOMAXPROCS` ignores
  cgroup CPU limits; set it explicitly.

## Tooling

- Build and vet: `go build ./...`, `go vet ./...`. Format: `gofmt -l .` lists files,
  `gofmt -w <path>` fixes.
- One test: `go test ./pkg/x -run 'TestName/subtest' -count=1`. Add `-failfast` or `-short`; omit
  `-v` unless the output is needed.
- Races: `go test -race ./...` after every concurrency change.
- Lint: `golangci-lint run ./...`. Modules: `go mod tidy`, `go mod why -m <module>`.
- Bench: `go test -run '^$' -bench 'BenchmarkX' -benchmem ./pkg/x`.
- Profile: add `-cpuprofile cpu.out -memprofile mem.out`, then `go tool pprof -top cpu.out`.

## Checks

- `go build`, `go vet`, `gofmt -l` (empty output) and `golangci-lint` are clean.
- Targeted tests pass with `-race -count=1`; `go test ./...` passes once before finishing.
- Every new goroutine has a stop condition and something waiting for it.
- Every returned error is wrapped with context or deliberately passed through; none is dropped.

## Pitfalls

- Shadowing `err` with `:=` inside an `if` or loop, so the outer `err` stays nil.
- Returning before `wg.Wait()` or `g.Wait()`, leaving workers running against dead state.
- Holding a lock while sending on a channel or calling a callback: deadlock.
- `time.Tick` in code that must stop; a `select` with `default` spinning a core.
- The test cache hides flakiness; use `-count=1` when timing or external state is involved.
