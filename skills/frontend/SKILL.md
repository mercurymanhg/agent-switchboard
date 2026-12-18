---
name: frontend
description: Builds production web UI with accessible markup, sound state and data fetching, and good Core Web Vitals. Use when writing or reviewing components, pages, forms, styles or browser tests.
---

# Frontend

Ship web UI that is accessible, fast on mid-range phones, and consistent with its codebase.

## When to use

- Creating or changing components, pages, layouts, forms or styles.
- Reviewing UI for accessibility, rendering or performance regressions; writing browser tests.

## First, read the project

- `package.json`: framework and major version, meta-framework (Next, Nuxt, Remix, SvelteKit, Astro),
  scripts. The lockfile names the package manager; use it and the existing scripts.
- Styling system (Tailwind config, CSS modules, CSS-in-JS, tokens) and the shared component
  directory. Reuse the existing Button, Input and Modal; never add a second styling system.
- Data layer in use (TanStack Query, SWR, Apollo, RTK Query, framework loaders), lint and format
  config (ESLint, Prettier, Biome), test setup (Vitest or Jest, Playwright or Cypress). Repo
  conventions beat this skill.

## Idioms

- Native elements first: `<button>` for actions, `<a href>` for navigation, a `<label>` bound to
  every input, `<dialog>` for modals. A clickable `<div>` has no focus, keyboard support or role.
- ARIA only where no native element exists; wrong ARIA is worse than none. Icon-only buttons need an
  accessible name. Every `<img>` has `alt`; decorative images use `alt=""`.
- Everything interactive works by keyboard with a visible `:focus-visible` ring; never remove an
  outline without a replacement. Modals trap focus, close on Escape and return focus to the trigger.
- Contrast is 4.5:1 for text, 3:1 for large text and UI controls. Never signal state by colour
  alone. Announce async results with `aria-live="polite"` or `role="alert"`. Honour
  `prefers-reduced-motion`.
- Layout: mobile-first flex and grid with `gap`, `minmax()` and `clamp()`; no fixed pixel widths on
  containers; `rem` for type. It must work at 320 CSS px wide and at 200% zoom.
- State, in order of preference: derive during render, URL (filters, tabs, pagination), local state,
  context for low-frequency values, a store only for shared client state. Server data lives in the
  query cache, not in a store copy.
- Fetching: render loading, error and empty states for every request. Abort or ignore stale
  responses (`AbortController`). Fetch in parallel, on the server or in a loader when the framework
  can. Mutations invalidate or update the cache; optimistic updates need a rollback path.
- Forms: a real `<form>` with a submit button so Enter works; other buttons inside it need
  `type="button"`. Set `type`, `inputmode`, `autocomplete` and `name`. Link errors with
  `aria-describedby` and `aria-invalid`, focus the first invalid field, block double submit. The
  server validates again.
- React: effects synchronise with external systems only. No effect to derive state, to respond to a
  user event, or to fetch when a loader or query library exists. Every subscription, timer or
  request started in an effect has a cleanup. Never lie in a dependency array.
- React keys are stable ids from the data; index keys corrupt state on insert, delete and reorder.
  Reset a subtree by changing its `key`, not with an effect. Never define a component inside
  another.
- `useMemo`, `useCallback` and `memo` only after the profiler shows a wasted render that matters;
  skip hand memoisation where the React Compiler is enabled.
- Server Components: server by default; put `"use client"` on the smallest leaf that needs state,
  effects or browser APIs. Props crossing the boundary must be serialisable. No secrets or
  server-only modules in client files. Reading `window` or `localStorage` during render breaks
  hydration.
- Testing Library: query by role and accessible name first, test id last. Use `userEvent` and await
  it. `findBy*` for async appearance, `queryBy*` only to assert absence.
- Playwright: `getByRole` and `getByLabel` locators with web-first assertions
  (`await expect(locator).toBeVisible()`). Never `waitForTimeout`. Stub the network with
  `page.route`.

## Performance and scale

- Targets at p75 on mobile: LCP 2.5 s, CLS 0.1, INP 200 ms.
- LCP: the hero image is in the initial HTML, not lazy, has `fetchpriority="high"`, and is sized
  with `srcset` and `sizes`. Preload critical fonts and use `font-display: swap`.
- CLS: `width` and `height` or `aspect-ratio` on every image, video, embed and ad slot. Reserve
  space for late content. Animate only `transform` and `opacity`.
- INP: keep handlers short, defer non-urgent updates (`startTransition` in React), debounce
  input-driven work, virtualise lists beyond a few hundred rows.
- Bundle: split by route; dynamic `import()` for heavy, rarely used code (editors, charts, maps).
  Check the size cost before adding a dependency.

## Tooling

Prefer the scripts in `package.json`. Otherwise:

- Types: `npx tsc --noEmit`. Lint: `npx eslint <path>`. Format: `npx prettier --check <path>`.
- One unit test: `npx vitest run <file> -t "<name>"` or `npx jest <file> -t "<name>"`.
- One browser test: `npx playwright test <file> -g "<title>" --project=chromium --reporter=line`.
  Add `--trace on` when debugging a failure.
- Audit: `npx lighthouse <url> --only-categories=performance,accessibility --quiet`.

## Checks

- Type check, lint and the touched tests pass.
- The flow completes with the keyboard alone; focus order is logical and always visible.
- Loading, error and empty states exist and each was rendered at least once.
- No layout shift on load, no horizontal scroll at 320 px, no console or hydration warnings.

## Pitfalls

- `{count && <List />}` renders `0`. Mutating state in place renders nothing new.
- Lazy-loading the LCP image, or importing a heavy library at the top of a shared module.
