---
name: java-kotlin
description: Writes JVM services in Java 17/21 and Kotlin with sound Spring Boot, JPA, concurrency and coroutine practice. Use when editing Java or Kotlin code, Gradle or Maven builds, or JVM runtime settings.
---

# Java and Kotlin

Write JVM services that are null-safe, immutable by default, and correct under transactions and
load.

## When to use

- Writing or reviewing Java or Kotlin services, libraries, Spring Boot code, JPA mappings or tests.
- Debugging slow queries, transaction bugs, pool exhaustion, memory growth or build failures.

## First, read the project

- Build tool: `pom.xml` or `build.gradle(.kts)`; always use the wrapper (`./mvnw`, `./gradlew`).
  With `gradle/libs.versions.toml`, dependency versions go there.
- Java level (`maven.compiler.release`, Gradle `toolchain`), Kotlin version and compiler plugins
  (`kotlin-spring`, `kotlin-jpa`), Spring Boot major: 2.x uses `javax.*`, 3.x uses `jakarta.*` and
  needs Java 17+.
- Lombok, nullness annotations, static analysis (Checkstyle, SpotBugs, Error Prone, Spotless,
  ktlint, detekt), Flyway or Liquibase, test stack (JUnit 5 or 4, Mockito or MockK, Testcontainers).
  Repo conventions beat this skill.

## Idioms

- Java records for immutable carriers and DTOs (not JPA entities), with validation and `List.copyOf`
  in the compact constructor. Sealed interfaces with a pattern-matching `switch` and no `default`
  (Java 21) make the compiler enforce exhaustiveness.
- Immutable by default: `final` fields, no setters, `List.copyOf`; `Collections.unmodifiableList` is
  only a view. Return empty collections, never null. `Optional` is a return type only, never a field
  or parameter, and never read with a bare `get()`.
- `==` on `Integer`, `Long` or `String` compares references. `BigDecimal.equals` compares scale; use
  `compareTo`. `equals` and `hashCode` together, never over mutable key fields.
- Virtual threads (Java 21) suit blocking I/O: one per task, never pooled, concurrency limited with
  a `Semaphore`. They give nothing to CPU-bound work. Before JDK 24, blocking inside `synchronized`
  pins the carrier thread; use `ReentrantLock`.
- Spring: constructor injection into `final` fields, no field `@Autowired`.
  `@ConfigurationProperties` over scattered `@Value`. Controllers return DTOs, never entities.
- `@Transactional` works through a proxy: a call through `this`, or a private method, bypasses it;
  so do `@Async` and `@Cacheable`. Rollback happens only for unchecked exceptions unless
  `rollbackFor` is set. No HTTP or messaging calls inside a transaction.
- JPA N+1 is a lazy association read in a loop: fix with `join fetch`, `@EntityGraph`, batch
  fetching or a DTO projection. `@ManyToOne` and `@OneToOne` default to EAGER; set `LAZY`. Paging
  with a collection fetch join pages in memory.
- Set `spring.jpa.open-in-view=false` for APIs. Never `ddl-auto=update` in production; use
  migrations and never edit an applied one. No Lombok `@Data` or Kotlin `data class` on entities.
- Kotlin: no `!!`; use `?.`, `?:` or `requireNotNull(x) { "why" }`. Java platform types are
  unchecked, so declare nullability at the interop boundary. `lateinit` only for framework
  injection.
- Kotlin `data class`: `copy()` is shallow, and properties declared in the body are left out of
  `equals`. A `sealed interface` with `when` used as an expression is exhaustive without `else`.
- Coroutines: structured concurrency only, no `GlobalScope`. `coroutineScope { }` with `async` for
  parallel work (a failure cancels siblings), `supervisorScope` when children are independent.
- Never swallow `CancellationException`; `runCatching` does, so avoid it in suspend code.
  Cancellation is cooperative: call `ensureActive()` in CPU loops.
- Blocking calls in coroutines go in `withContext(Dispatchers.IO)`. No `runBlocking` on request
  threads. Thread-bound context (MDC, security context, JDBC transactions) does not follow a
  coroutine across dispatchers. Test with `runTest`.
- JUnit 5 slice tests (`@WebMvcTest`, `@DataJpaTest`) over `@SpringBootTest`; Testcontainers over
  H2.

## Performance and scale

- Thread pools: bounded queue plus an explicit rejection policy. `Executors.newFixedThreadPool` has
  an unbounded queue and `newCachedThreadPool` unbounded threads. Separate blocking I/O from CPU
  work.
- HikariCP defaults to 10 connections; exhaustion usually means long transactions or remote calls
  inside them. Set timeouts on every HTTP client and query; defaults are often infinite.
- Containers: size the heap with `-XX:MaxRAMPercentage` and leave headroom for metaspace, thread
  stacks and direct buffers. Diagnose before tuning: `-Xlog:gc*`, `-XX:+HeapDumpOnOutOfMemoryError`,
  JFR.

## Tooling

- Gradle one test: `./gradlew :module:test --tests 'com.acme.FooTest.method' --console=plain`.
- Maven one test: `./mvnw -q -pl <module> test -Dtest='FooTest#method'`.
- Everything: `./gradlew check` or `./mvnw verify`.
- Dependencies: `./gradlew :module:dependencies --configuration runtimeClasspath`,
  `./mvnw dependency:tree`.
- Runtime: `jcmd <pid> Thread.print`, `jcmd <pid> GC.class_histogram`,
  `jcmd <pid> JFR.start duration=60s filename=rec.jfr`.

## Checks

- The build compiles with no new warnings; targeted tests pass, then `check` or `verify` once.
- Every `@Transactional` method is public and entered through the proxy.
- Query count for a changed endpoint does not grow with row count (read the SQL log in a test).
- Every new executor, HTTP client and query has a bound and a timeout.

## Pitfalls

- Mixing `org.junit.Test` with `org.junit.jupiter.api.Test`: tests are skipped without an error.
- Kotlin classes are final: Spring proxies need the `kotlin-spring` plugin or `open`.
- `Dispatchers.IO` is capped at 64 threads by default; blocking calls can starve it.
