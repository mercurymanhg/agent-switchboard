---
name: typescript
description: Writes strict TypeScript for Node and bundlers with sound types, boundary validation and safe async. Use when editing .ts files, tsconfig, module settings or fixing type and promise bugs.
---

# TypeScript

Write strict TypeScript whose types tell the truth about the values present at runtime.

## When to use

- Writing or reviewing `.ts`/`.tsx`, `tsconfig.json`, or package module settings.
- Fixing type errors, module resolution failures, or async bugs in Node services and libraries.

## First, read the project

- `tsconfig.json` and everything it `extends`: `strict`, `module`, `moduleResolution`, `target`,
  `paths`, project references. `npx tsc --showConfig` prints the resolved result.
- `package.json`: `type`, `exports`, `engines`, scripts. The lockfile names the package manager.
- How TS runs: `tsc` emit, a bundler, `tsx` or `ts-node`, or Node type stripping. Single-file
  transpilers need `isolatedModules` and never type-check, so `tsc --noEmit` must still run.
- ESLint (`eslint.config.*`) or Biome, the formatter, the test runner (Vitest, Jest, `node:test`),
  and the schema library already installed (zod, valibot, typebox). Repo conventions beat this
  skill.

## Idioms

- Keep `strict` on. New projects add `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`,
  `noImplicitOverride` and `noFallthroughCasesInSwitch`. Never loosen a flag to make code compile.
- `unknown`, not `any`, for values of unknown shape; narrow before use. `as` only after a runtime
  check, or as `as const`. No `!` unless the invariant is proven on the adjacent line.
  `@ts-expect-error` with a reason, never `@ts-ignore`.
- Model variants as discriminated unions, not bags of optional fields:
  `{ kind: "ok"; data: T } | { kind: "err"; error: E }`. `satisfies` checks a literal against a type
  without widening it.
- Make every switch over a union exhaustive:
  `default: { const x: never = v; throw new Error("unhandled"); }`.
- Types are erased. Validate at every boundary (HTTP bodies, env vars, `JSON.parse`, DB rows, queue
  messages, storage) with the project's schema library and infer the type from the schema.
  `JSON.parse(s) as Foo` is an unchecked claim.
- `catch (e)` is `unknown`: narrow with `instanceof Error`. Throw only `Error` subclasses. Keep the
  chain with `new Error("msg", { cause: e })`.
- Prefer string literal unions or `as const` objects to `enum`; `const enum` breaks under
  `isolatedModules`. Never use `Function`, `Object` or `{}` as types. `import type` for type-only
  imports.
- Explicit return types on exported functions. `readonly` on inputs you do not mutate. Brand ids
  that must not be mixed up. `Map` for dynamic keys, not `Record<string, T>`.
- ESM or CJS: `type` in `package.json` decides how `.js` loads; `.mts` and `.cts` override it. Under
  `module: nodenext`, relative imports need the `.js` extension, even from `.ts` sources.
- ESM has no `__dirname` or `require`: use `import.meta.dirname` (Node 20.11+) or
  `fileURLToPath(import.meta.url)`, and `createRequire`. CJS loads ESM with `await import()`.
- `moduleResolution: bundler` only when a bundler consumes the output; published Node packages use
  `nodenext`. In `exports`, list the `types` condition first. `tsc` does not rewrite `paths` on
  emit; the runtime or bundler must resolve them.
- Every promise is awaited, returned or explicitly handled. Enable
  `@typescript-eslint/no-floating-promises` and `no-misused-promises`.
- `arr.forEach(async ...)` does not wait: use `for...of` (serial) or `Promise.all(arr.map(...))`.
- Inside `try`, write `return await p`; a bare `return p` leaves before the `catch` can see a
  rejection.
- `Promise.all` rejects on the first failure while the rest keep running; use `Promise.allSettled`
  when every outcome matters. Pass an `AbortSignal` (`AbortSignal.timeout(ms)`) to all I/O.

## Performance and scale

- Unbounded `Promise.all(items.map(io))` exhausts sockets, memory and rate limits. Bound it with the
  installed limiter (p-limit or similar) or N workers draining one shared iterator.
- Do not block the event loop: no sync `fs`, sync crypto or huge `JSON.parse` on request paths.
  CPU-heavy work goes to `worker_threads` or another process.
- Leaks: unbounded `Map` caches, listeners never removed, timers never cleared. Cap caches; use
  `WeakMap` for per-object metadata.
- Type-check time: `skipLibCheck`, `incremental`, project references, explicit return types. Find
  hotspots with `npx tsc --extendedDiagnostics`.

## Tooling

Prefer the scripts in `package.json`. Otherwise:

- Check: `npx tsc --noEmit --pretty false`; `-p <tsconfig>` for one project, `npx tsc -b` for
  references.
- Lint: `npx eslint <path> --max-warnings 0`. Format: `npx prettier --check <path>` or
  `npx biome check <path>`.
- One test: `npx vitest run <file> -t "<name>"`, `npx jest <file> -t "<name>"`, or
  `node --test --test-name-pattern="<name>" <file>`.
- Profile: `node --cpu-prof <script>`, `node --heap-prof <script>`, `npx tsc --generateTrace <dir>`.

## Checks

- `tsc --noEmit` is clean, with no new `any`, `as`, `!` or `@ts-ignore` in the diff.
- Every external input in the diff is parsed by a schema before use.
- Every switch over a union has a `never` default; the floating-promise lint rule passes.
- Fan-out over user-sized input is bounded and cancellable.

## Pitfalls

- `x?: T` and `x: T | undefined` differ under `exactOptionalPropertyTypes`.
- Type predicates (`x is Foo`) are unchecked; one wrong predicate poisons every caller.
- Default-importing a CJS module under `nodenext` can yield the namespace object, not the export.
