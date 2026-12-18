---
name: incident
description: Handles a production incident by stabilising first, then gathering read-only evidence, ranking hypotheses and writing a blameless postmortem. Use when production is degraded or down.
---

# Incident

Restore service first, find the cause second, and leave a record that prevents a repeat.

## When to use

- Production is down, degraded, or returning wrong results for real users.
- Writing updates or a postmortem for an incident in progress or just resolved.

Not for: a bug with no production impact, or a failing test. Debug those normally.

## Hard rule

Evidence gathering is read-only. Any mutating action in production (rollback, restart, flag
change, scaling, data fix) is proposed with its exact command and expected effect, and runs
only after the user confirms.

## Procedure

1. Establish impact in one line: what is broken, for whom, since when, how badly.
2. Start a timeline now. Append every observation and action with its time and source.
3. Stabilise before diagnosing. Ask: what changed recently? Check deploys, config and flag
   changes, migrations, infrastructure changes, and dependency status.
   - A change correlates with the start: propose reverting it (rollback or flag off).
   - No change found: propose the least risky mitigation (shed load, scale out, fail over,
     disable the failing feature).
   Mitigation does not need a root cause. Do not hold a rollback to debug live.
4. Before any restart or rollback destroys it, capture volatile evidence: recent logs,
   metrics snapshot, thread or heap dump if cheap.
5. Gather evidence, cheapest and most bounded first:
   - Dashboards: error rate, latency, saturation, by version, zone, and endpoint.
   - Logs: filter by time window and error level, tail a bounded number of lines.
   - One failing request traced end to end by correlation id.
6. Rank hypotheses. For each: the evidence for, the evidence against, and the cheapest
   read-only check that would confirm or kill it. Test the most likely cheap one first.
7. Send updates on a fixed cadence, even when nothing has changed.
8. Declare resolved only when user-facing metrics are back at baseline and have held.
9. Write the postmortem within days, while details are fresh. Blameless: describe what the
   system and process allowed, not who erred. Every action item has an owner and a due date.

## Checks

- [ ] Impact and start time are stated with a source.
- [ ] Mitigation was proposed before root-cause analysis began.
- [ ] No production mutation ran without user confirmation.
- [ ] Each hypothesis lists evidence for and against, not just a guess.
- [ ] Recovery is shown by a metric returning to baseline, not by absence of complaints.
- [ ] Postmortem action items each have an owner, a due date, and a way to verify.

## Output

```
STATUS UPDATE - <time> - <investigating | mitigating | monitoring | resolved>
Impact: <what, who, since when, severity>
Current state: <what we know; what we do not>
Actions taken: <action -> effect>
Next: <action, owner>   Next update: <time>

POSTMORTEM: <title>
Summary: <what happened, impact, duration>
Timeline: <time - event - source>
Detection: <how found; time from start to detection>
Root cause: <mechanism>   Contributing factors: <...>
What went well / what went poorly / where we got lucky: <...>
Action items: <action - type (prevent|detect|mitigate) - owner - due>
```

## Pitfalls

- Debugging while users are down. Roll back, then investigate at leisure.
- Restarting everything destroys the evidence and may only hide the fault until next load.
- Anchoring on the first hypothesis. Look for evidence that would disprove it.
- Correlation with a deploy is a reason to roll back, not proof of cause.
- Several people changing production at once makes cause and effect unreadable.
- "Human error" as a root cause. Ask why the system made the error easy and undetected.
- Pulling unbounded logs under pressure floods the context and slows every later step.
- Action items without owners do not happen.
