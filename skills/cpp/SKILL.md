---
name: cpp
description: Writes modern C++17/20/23 with explicit ownership, no undefined behaviour, target-based CMake and measured performance. Use when editing C++ or CMake, or chasing lifetime, race or ABI bugs.
---

# C++

Write modern C++ (17/20/23) that is free of undefined behaviour, explicit about ownership, and fast.

## When to use

- Writing or reviewing C++ sources, headers, templates or CMake files.
- Hunting crashes, lifetime bugs, data races, ABI breaks, slow builds or slow hot paths.

## First, read the project

- Build: `CMakeLists.txt`, `CMakePresets.json`, or Bazel or Meson files. Find the standard
  (`CMAKE_CXX_STANDARD`, `cxx_std_NN`), the CI compilers and the warning flags.
- Dependencies (`vcpkg.json`, `conanfile.*`, `FetchContent`, vendored) and policy: exceptions and
  RTTI on or off, error style (exceptions, `std::expected`, status codes), naming.
- `.clang-format`, `.clang-tidy`, `compile_commands.json`, the test framework (GoogleTest, Catch2,
  doctest), sanitizer presets. Repo conventions beat this skill.

## Idioms

- RAII for every resource: no naked `new`, `delete` or `malloc`, no manual `lock`/`unlock`. Use
  `std::make_unique`, lock guards, and custom deleters for C handles.
- Rule of zero: compose from self-managing members. Declaring any of destructor, copy or move means
  declaring or deleting all five; a user-declared destructor suppresses implicit moves, which then
  silently copy. Move operations are `noexcept`, or `std::vector` copies on growth.
- Ownership lives in the type: `unique_ptr` owns (the default), `shared_ptr` only for truly shared
  lifetime, raw pointers and references never own. Pass `unique_ptr` by value to transfer, `T&` or
  `T*` to use.
- `std::move` is a cast; a moved-from object may only be assigned or destroyed. Never
  `return std::move(local)`; it defeats copy elision. Moving a `const` object copies.
  `std::forward<T>` only with a deduced `T&&`.
- `const` member functions and `const&` parameters by default, but no `const` data members: they
  kill assignment and move. `explicit` single-argument constructors, `override` on every override,
  `[[nodiscard]]` on status and resource returns.
- Undefined behaviour lets the optimiser delete your check. Rule out signed overflow, out-of-bounds
  access, null or dangling dereference, use after free or move, uninitialised reads, data races,
  strict-aliasing and ODR violations. Type-pun with `std::memcpy` or `std::bit_cast` (C++20), never
  with casts.
- Views borrow: never store or return a `std::string_view` or `std::span` into a local or temporary.
  `std::string_view v = make_string();` dangles at the semicolon. `string_view::data()` is not
  NUL-terminated.
- Lifetime extension covers only a temporary bound directly to a local `const&`, not one reached
  through a call: `for (auto& x : f().items())` dangles before C++23. `[&]` lambdas that outlive
  their scope dangle; so do coroutine reference parameters after the first suspension.
- `vector` growth and `unordered_map` rehash invalidate references and iterators; erase with the
  returned iterator or `std::erase_if` (C++20). `i < v.size() - 1` underflows when empty; use
  `std::ssize` (C++20).
- Templates: constrain with concepts (C++20) and prefer `if constexpr` to SFINAE. `constexpr` where
  it can be, `constinit` for statics; initialisation order across translation units is unspecified.
- A data race is UB, not a stale read. `std::atomic` makes single operations atomic; check-then-act
  needs `compare_exchange` or a lock. Lock several mutexes with one `std::scoped_lock(a, b)`; never
  call unknown code under a lock. Prefer `std::jthread` (C++20): destroying a joinable `std::thread`
  terminates.
- CMake: targets only. `target_link_libraries(t PRIVATE|PUBLIC|INTERFACE dep)`: PUBLIC if the
  dependency appears in t's headers, PRIVATE if only in its sources, INTERFACE for header-only.
  Never `include_directories`, `link_libraries`, `add_definitions` or `CMAKE_CXX_FLAGS` edits.
- ABI: changing layout, virtual order or inline bodies in public headers breaks binary
  compatibility; use pimpl for stable libraries and export symbols explicitly under
  `-fvisibility=hidden`. All translation units share one standard library and one set of debug
  macros.

## Performance and scale

- Measure optimised builds only (`RelWithDebInfo`). Benchmarks must defeat dead-code elimination
  (`benchmark::DoNotOptimize`) and compare repeated runs.
- Layout dominates: contiguous containers over node-based ones, struct-of-arrays for hot loops, hot
  and cold fields split, no per-element virtual call or pointer chase.
- Allocation: `reserve`, reuse buffers, none in hot loops. `std::function` may allocate and blocks
  inlining; `shared_ptr` copies are atomic operations; `for (auto x : c)` copies each element.
- False sharing: `alignas(64)` on per-thread counters. Compile time: forward declarations, pimpl,
  `extern template`, `target_precompile_headers`; find the cost with clang `-ftime-trace`.

## Tooling

- Configure: `cmake --preset <name>`, or `cmake -S . -B build -DCMAKE_BUILD_TYPE=RelWithDebInfo`.
- Build one target: `cmake --build build --target <tgt> --parallel`.
- One test: `ctest --test-dir build -R <regex> --output-on-failure`, or
  `--gtest_filter='Suite.Case'`.
- Sanitizers, on compile and link: `-fsanitize=address,undefined -fno-omit-frame-pointer -g`, plus
  `-fno-sanitize-recover=all` so UBSan fails the run. `-fsanitize=thread` needs its own build.
- Analysis: `clang-tidy -p build <file>`. Format: `clang-format --dry-run --Werror <file>`, `-i` to
  fix.

## Checks

- Builds with no new warnings; `clang-tidy` and `clang-format` are clean on touched files.
- Touched tests pass under ASan and UBSan; concurrent code also passes under TSan.
- Every new type states its ownership and has correct or deleted copy and move.
- No view, reference, iterator or lambda capture outlives what it refers to.

## Pitfalls

- An unnamed guard, `std::lock_guard{m};`, unlocks at the semicolon. Name it.
- `const auto& r = std::min(a, f());` dangles. `auto x = ref();` copies: `auto` drops references.
- `operator[]` on `std::map` inserts. `vector<bool>` returns proxies. `std::endl` flushes.
