---
name: expert-panel
description: Reviews a design through three independent lenses (hyperscale, enterprise cloud, data platform) and synthesises one recommendation. Use when a design is costly to reverse or contested.
---

# Expert Panel

Get three independent reviews of one design, then reconcile them into a single recommendation.

## When to use

- A design with a hard-to-reverse decision: data model, partitioning, region layout, tenancy.
- Reviewers disagree, or the author wants the design attacked before committing.

Not for: small changes, or designs without numbers. Run `principal-architect` first; a panel
reviewing a vague design returns vague findings three times and costs three times as much.

## The lenses

Each lens draws on publicly documented practice. None speaks for, or is endorsed by, any vendor.

- Hyperscale lens (practices documented in the Google SRE books and public design-review
  culture): SLOs and error budgets, overload and load shedding, cascading failure, zone and
  cell isolation, safe rollout, toil.
- Enterprise lens (practices documented in the Azure and AWS Well-Architected Frameworks and
  the Azure cloud design patterns): reliability, security, cost, operations, and performance
  pillars; identity, network segmentation, compliance, landing zones, governance.
- Data lens (practices documented in Oracle Maximum Availability Architecture material and
  mainstream database engineering): isolation levels, indexing, partitioning, replication,
  backup and recovery, HA/DR with RPO and RTO.

## Procedure

1. Write the brief once: the design, the numbers (rate, data size, latency and availability
   targets, growth), constraints, and the specific decision under review. Point at files
   instead of pasting them.
2. If the host supports subagents, dispatch `architect-hyperscale`, `architect-enterprise`,
   and `architect-data` in parallel with the identical brief.
3. Keep them blind. Do not pass one lens's findings to another. Do not include your own
   opinion of the design or a preferred answer in the brief.
4. No subagents? Run the lenses yourself one at a time. Write each review completely before
   starting the next, and state in the output that the lenses were not independent.
5. Collect the three reports. Do not start synthesis until all three have returned.
6. Synthesise:
   - Agreements: risks raised by two or more lenses. These are the strongest signal.
   - Disagreements: state each side's reasoning and the fact that would settle it.
   - Singletons: raised by one lens only. Keep if the failure scenario is concrete.
7. Spot-check any finding that drives the recommendation against the actual code or config.
   A subagent reports mistakes in the same confident tone as facts.
8. Give one recommendation. If the lenses conflict, choose, and say what you traded away.

## Checks

- [ ] All three lenses received the same brief, word for word.
- [ ] No lens saw another lens's output before reporting.
- [ ] Every risk in the synthesis has a failure scenario, not just a label.
- [ ] Each disagreement names the measurement or decision that resolves it.
- [ ] Exactly one recommendation, with an owner-ready next step.

## Output

```
# Panel review: <design>
Independence: <parallel blind subagents | sequential, not independent>

Agreements (2+ lenses):
- <risk> - <failure scenario> - raised by <lenses>
Disagreements:
- <topic>: <lens> says <X> because <...>; <lens> says <Y> because <...>
  Settled by: <measurement or decision>
Single-lens findings worth keeping:
- <risk> - <scenario> - <lens>
Breaks first at 10x: <component, per lens if they differ>

Recommendation: <one decision>
Traded away: <what this choice costs>
Before building: <ordered actions>
Open questions: <question -> who can answer>
```

## Pitfalls

- Leaking your hypothesis into the brief. The lenses will confirm it.
- Averaging three opinions into a compromise nobody recommended.
- Treating a count of findings as severity. One data-loss scenario outweighs ten nits.
- Re-running the panel after small edits. Re-run only the lens whose concern changed.
