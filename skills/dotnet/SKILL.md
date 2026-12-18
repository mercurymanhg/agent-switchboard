---
name: dotnet
description: Writes C# and .NET code with nullable safety, correct async, disposal, DI lifetimes and EF Core usage. Use when editing C# projects, csproj files or EF migrations, or fixing async or allocation bugs.
---

# .NET and C#

Write C# that is null-safe, async end to end, correct about lifetimes, and cheap in allocations.

## When to use

- Writing or reviewing C# code, project files, ASP.NET Core services, EF Core models or tests.
- Debugging deadlocks, thread-pool starvation, captive dependencies, slow queries or memory growth.

## First, read the project

- `*.sln`, `*.csproj` (`TargetFramework`, `Nullable`, `LangVersion`, `TreatWarningsAsErrors`),
  `global.json` (SDK pin), `Directory.Build.props`. With `Directory.Packages.props`, package
  versions go there, not in the `.csproj`.
- `.editorconfig` sets style and analyzer severities; it is the house rule book.
- Test framework (xUnit, NUnit, MSTest), mocking library, EF Core provider and `Migrations` folder,
  minimal APIs or controllers, and whether this is .NET Framework (it has a synchronization
  context). Repo conventions beat this skill.

## Idioms

- Nullable reference types stay enabled, but annotations are compile-time only: still guard boundary
  arguments (`ArgumentNullException.ThrowIfNull(x)`, .NET 6+) and validate deserialised DTOs. No `!`
  or `= null!` to silence warnings; use `required` members (C# 11) or constructors.
- Async all the way. Never `.Result`, `.Wait()` or `.GetAwaiter().GetResult()` on an incomplete
  task: it deadlocks under a synchronization context and starves the thread pool everywhere else.
- `async void` only for event handlers; elsewhere an exception crashes the process. No `Task.Run`
  around I/O in server code. Never await a `ValueTask` twice.
- `ConfigureAwait(false)` on every await in general-purpose library code; it is unnecessary in
  ASP.NET Core application code.
- Every async public method takes a `CancellationToken` last and passes it to every call below.
  `OperationCanceledException` is not a failure: do not log it as an error or wrap it.
- `Task.WhenAll` rethrows only the first exception when awaited. Fire-and-forget tasks lose
  exceptions and die at shutdown; use a `BackgroundService` and a queue.
- `lock` cannot contain `await`; use `SemaphoreSlim.WaitAsync` with `try`/`finally`. Never lock on
  `this`, a `Type` or a string.
- `using` or `await using` for every disposable you create; never dispose what the container
  injected. Implement `IAsyncDisposable` when cleanup is async. Returning an un-awaited task from
  inside a `using` block disposes the resource first.
- `HttpClient`: never one per request (socket exhaustion). Use `IHttpClientFactory`, or one
  long-lived client with `PooledConnectionLifetime` set so DNS changes are seen.
- DI lifetimes: a singleton must not depend on a scoped service (captive dependency); the scoped
  instance then lives forever, shared across requests. From a singleton or `BackgroundService`,
  inject `IServiceScopeFactory` and create a scope per operation. Enable `ValidateScopes` and
  `ValidateOnBuild`.
- `DbContext` is scoped and not thread-safe: no concurrent queries on one context, so no
  `Task.WhenAll` over it. Use `IDbContextFactory<T>` for parallel work.
- EF Core N+1 is navigation access in a loop: fix with a `Select` projection to a DTO, or `Include`.
  Several collection `Include`s multiply rows; use `AsSplitQuery()`. `AsNoTracking()` for read-only
  queries.
- EF Core calls are async and take the token: `ToListAsync(ct)`, `SaveChangesAsync(ct)`.
  `ExecuteUpdateAsync` and `ExecuteDeleteAsync` (EF 7+) bypass the change tracker. `FromSqlRaw` with
  concatenated input is SQL injection.
- Migrations: generate, then read the code; a rename scaffolds as drop plus add and loses data
  unless changed to `RenameColumn`. Never edit an applied migration or mix in `EnsureCreated()`. Do
  not call `Migrate()` at startup with several instances; apply in the deploy step.

## Performance and scale

- Thread-pool starvation from sync-over-async is the classic outage: latency climbs while CPU stays
  low.
- Bound fan-out with `Parallel.ForEachAsync` (.NET 6+) and `MaxDegreeOfParallelism`, or a
  `SemaphoreSlim`.
- `Span<T>` and `ReadOnlySpan<char>` for slicing and parsing instead of `Substring` and `Split`. A
  span cannot be a class field, cross an `await` or be captured by a lambda; use `Memory<T>` there.
  `stackalloc` only for small constant sizes.
- `ArrayPool<T>.Shared`: return in `finally`; the rented array may be longer than requested and
  dirty. Arrays of 85,000 bytes or more land on the large object heap, so stream big payloads.

## Tooling

- Build: `dotnet build --nologo -v q`; add `-warnaserror` to prove a clean build.
- One test: `dotnet test <Tests.csproj> --filter "FullyQualifiedName~Namespace.Class.Method"`.
- Format: `dotnet format`; verify with `dotnet format --verify-no-changes`.
- EF Core: `dotnet ef migrations add <Name>`, `dotnet ef migrations script --idempotent`,
  `dotnet ef database update`.
- Analyzers: severities live in `.editorconfig`. Enforce CA2016 (forward the token), CA1849 (sync
  call in async code), CA2000 (dispose) and, in libraries, CA2007 (`ConfigureAwait`).

## Checks

- Builds with no new warnings, nullable ones included; `dotnet format --verify-no-changes` passes.
- No `.Result`, `.Wait()`, `async void` or dropped `CancellationToken` in the diff.
- Every disposable created in the diff is disposed; no singleton captures a scoped service.
- Model changes come with a reviewed migration and an updated model snapshot.

## Pitfalls

- A transient `IDisposable` resolved from the root provider lives until shutdown.
- `IOptions<T>` never reloads; `IOptionsSnapshot<T>` is scoped and cannot enter a singleton.
- A long-lived tracking `DbContext` grows without bound and serves stale entities.
- `throw ex;` resets the stack trace; write `throw;`.
