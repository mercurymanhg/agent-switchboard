---
name: rust
description: Writes idiomatic Rust with sound ownership design, typed errors, safe async and minimal unsafe. Use when editing Rust crates or Cargo manifests, or fixing borrow, lifetime, Send or tokio bugs.
---

# Rust

Write idiomatic Rust where ownership is designed, errors are typed, and async code cannot stall.

## When to use

- Writing or reviewing Rust crates, workspaces, `Cargo.toml` features or tests.
- Fixing borrow checker, lifetime, `Send`/`Sync`, async runtime or `unsafe` problems.

## First, read the project

- `Cargo.toml`: `edition`, `rust-version` (MSRV gates language and std APIs), `[workspace]`,
  `[features]`, `[lints]`. Also `rust-toolchain.toml`, `.cargo/config.toml`, `clippy.toml`,
  `rustfmt.toml`.
- Crate attributes such as `#![forbid(unsafe_code)]` or `#![no_std]`, and whether the crate is a
  library (public API, semver) or a binary.
- Crates already chosen for errors (thiserror, anyhow, eyre), async (tokio, async-std, smol) and
  logging (tracing, log). Do not add a competitor. Repo conventions beat this skill.

## Idioms

- A borrow error signals a design problem; do not silence it with `.clone()`, `Rc<RefCell<_>>` or
  `'static`. In order: shorten the borrow, pass `&T` or `&mut T`, give the data one owner, use
  indices for graphs, `Arc` for real cross-thread sharing.
- Parameters: `&str` not `&String`, `&[T]` not `&Vec<T>`, `&Path` not `&PathBuf`. Take an owned
  value when it will be stored, so the caller decides whether to clone.
- Libraries define typed errors with thiserror (`#[error]`, `#[from]`) and never expose
  `anyhow::Error` or `Box<dyn Error>`. Applications use `anyhow::Result` and add `.context(...)` at
  each layer. Propagate with `?`. `Display` must not repeat `source()`.
- No `unwrap()` or `expect()` outside tests, except a proven invariant written as
  `expect("why this cannot fail")`. Equally panicking: `v[i]`, `s[a..b]` off a char boundary, a
  `RefCell` double borrow.
- Integer overflow panics in debug and wraps in release: use `checked_*`, `saturating_*` or
  `wrapping_*`. `as` truncates silently; use `try_from`.
- Make invalid states unrepresentable: enums instead of bool flags plus `Option` fields, newtypes
  for ids and units. Match your own enums without `_` so a new variant fails to compile.
- Generics for static dispatch and hot paths, at a cost in compile time and code size; `dyn Trait`
  for heterogeneous collections and plugin points; an enum when the set is closed. No trait for a
  single implementation.
- Let elision work; name lifetimes only to relate inputs to outputs. A struct with a lifetime
  parameter infects every user: own the data unless it is a short-lived view. `T: 'static` means no
  non-static borrows, not "lives forever".
- `let Some(x) = opt else { return ... };`, never `is_some()` then `unwrap()`. `let _ = guard;`
  drops at once; `let _guard = ...;` holds to the end of scope.
- Async: never block the executor. No `std::thread::sleep`, `std::fs` or blocking clients in async
  code; use the tokio equivalents or `tokio::task::spawn_blocking`.
- Do not hold a `std::sync::MutexGuard`, `Rc` or `RefCell` borrow across `.await`: the future stops
  being `Send` and `tokio::spawn` rejects it. Drop the guard first; `tokio::sync::Mutex` only when
  the lock must span an await.
- Dropping a future cancels it at its current `.await`. `tokio::select!` drops the losing branches:
  `read_exact`, `write_all` and `read_line` lose progress, while `mpsc::Receiver::recv` is
  cancel-safe. Create the future once outside the loop, `tokio::pin!` it and select on `&mut fut`.
- Dropping a `JoinHandle` detaches the task and hides its panic. Keep handles or use `JoinSet`, and
  shut down through a signal that is awaited.
- `unsafe`: the smallest block, a `// SAFETY:` comment naming the invariants upheld, a safe wrapper
  that cannot be misused, a `# Safety` section on every `unsafe fn`. Never alias `&mut` or reference
  uninitialised, misaligned or dangling memory; use `MaybeUninit`. `#[repr(C)]` for FFI types.
- Features are additive: enabling one never removes API or changes behaviour, because Cargo unifies
  them across the graph. No mutually exclusive features.

## Performance and scale

- Measure `--release` only. Allocation: `Vec::with_capacity`, reuse buffers with `clear()`, no
  `format!` or `to_string()` in hot loops; borrow instead of cloning `String` and `Vec`.
- Bound concurrency with `tokio::sync::Semaphore`, `buffer_unordered(n)` or a bounded
  `mpsc::channel(n)`; avoid unbounded channels. Put `tokio::time::timeout` on network I/O.
- `File` is unbuffered: wrap it in `BufReader` or `BufWriter` and flush.
- The default `HashMap` hasher resists HashDoS and is slower; swap it only for trusted keys.

## Tooling

- Fast loop: `cargo check --all-targets --message-format=short`.
- One test: `cargo test -p <crate> <name_filter>`; `--test <file>` for one integration file.
- Lint: `cargo clippy --all-targets --all-features -- -D warnings`.
- Format: `cargo fmt --all`; verify with `cargo fmt --all -- --check`.
- Dependencies: `cargo tree -d` for duplicates, `cargo update -p <crate>` for one crate.
- Unsafe code: `cargo +nightly miri test`.

## Checks

- `cargo fmt --check`, clippy with `-D warnings` and targeted tests pass; the full suite passes
  once.
- No new `unwrap`, `expect`, `panic!` or indexing on untrusted data outside tests.
- No new `.clone()` added only to satisfy the borrow checker.
- Every `unsafe` block has a `// SAFETY:` comment and its tests pass under Miri.
- Builds with `--no-default-features` and with `--all-features`.

## Pitfalls

- Adding a variant or field to a public type without `#[non_exhaustive]` is a breaking change.
- `#[cfg(feature = ...)]` code is skipped by default checks and rots unnoticed.
- `Drop` cannot return errors or await; do fallible cleanup in an explicit method.
