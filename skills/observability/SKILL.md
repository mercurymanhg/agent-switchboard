---
name: observability
description: Instruments code with structured logs, metrics, traces and SLO alerts so production behaviour is diagnosable. Use when adding a feature, endpoint or job, or when an issue cannot be diagnosed.
---

# Observability

Add the signals that let someone answer "what happened and why" without a new deploy.

## When to use

- Shipping a new endpoint, consumer, job, or external call.
- An incident or bug report could not be diagnosed from existing data.
- Defining or repairing alerts.

Not for: debugging one failure right now (`incident`). Not for adding telemetry "everywhere";
instrument the paths in scope.

## Procedure

1. Write the questions an operator will ask about this code: is it working, how fast, how
   loaded, and for a failed request, where and why. Each signal must answer one of them.
2. Reuse the project's existing logging, metrics, and tracing libraries and conventions.
   If none exist, prefer OpenTelemetry APIs over a vendor SDK.
3. Logs:
   - Structured (key-value or JSON), one event per line, stable field names.
   - Every line carries a correlation id: the trace id, or a request id accepted from the
     caller and generated at the edge when absent.
   - Log at decision and failure points, with the inputs needed to reproduce (ids, not
     payloads). Error logs include the error type and the operation that failed.
   - Levels mean something: error needs action, warn is unexpected but handled, info is a
     state change, debug is off in production.
4. Metrics:
   - Request-driven code: RED. Rate, errors, duration (as a histogram, not an average).
   - Resources (pools, queues, hosts): USE. Utilisation, saturation, errors.
   - Queues and jobs: depth, age of oldest item, processing time, failure count.
   - Labels come from small fixed sets: route template, method, status class, dependency.
5. Traces:
   - A span per inbound request and per outbound call (HTTP, database, queue).
   - Propagate context across process boundaries (W3C `traceparent`), including through
     queues by carrying it in message metadata.
   - Record errors on the span. Sample rather than trace everything at high volume.
6. Alerts:
   - Alert on symptoms users feel, defined as an SLO: an indicator, a target, a window.
   - Page on error-budget burn rate over paired long and short windows, not on a single
     threshold crossing. Slow burn opens a ticket instead of paging.
   - Every alert names what is wrong and links to a runbook or first diagnostic step.
7. Verify by causing a failure locally: confirm the log line, metric, and span appear and
   can be joined by the correlation id.

## Checks

- [ ] A failed request can be followed across services by one id.
- [ ] Duration is recorded as a histogram with percentiles available.
- [ ] No label takes its value from user ids, emails, raw URLs, or free text.
- [ ] No secret, token, credential, or personal data appears in any log, label, or span.
- [ ] Each alert maps to an SLO and has an action. No alert exists that nobody would act on.
- [ ] Signals were observed firing in a forced-failure test.

## Output

```
Scope: <endpoints, jobs, dependencies instrumented>
Logs: <events added; correlation id field; fields per event>
Metrics: <name, type, labels and their value sets>
Traces: <spans added; propagation points>
SLO: <indicator> >= <target> over <window>
Alerts: <condition -> page | ticket -> first diagnostic step>
Redaction: <fields excluded or masked>
Verified: <failure induced; signals seen; joined by id yes/no>
Gaps: <what is still not observable>
```

## Pitfalls

- High-cardinality labels. Each distinct value is a new time series; an id as a label can
  take down the metrics backend and the budget.
- Logging request or response bodies. That is where secrets and personal data hide.
- Averages for latency. They hide the tail that users complain about.
- Alerting on causes (CPU high) instead of symptoms (requests failing) produces noise.
- Logging the same error at every layer of the stack. Log once, where it is handled.
- Lost trace context across async boundaries, thread pools, and message queues.
- Health checks and synthetic traffic counted in the SLO flatter the numbers.
