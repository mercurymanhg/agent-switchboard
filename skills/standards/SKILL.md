---
name: standards
description: Finds the idiomatic way to implement something and fits it to this codebase, with repo convention winning unless it is a defect. Use when unsure how a thing is normally done here or in the ecosystem.
---

# Standards

Decide how to implement something by reconciling the repo's existing convention with the
ecosystem standard, and record the rejected alternative.

## When to use

- Adding something the repo already does elsewhere: error handling, logging, config, validation,
  naming, file layout, HTTP handlers, migrations, tests.
- Two plausible approaches exist and the choice will be copied by later code.
- A reviewer would reasonably ask "why not the usual way".

Do not use it for throwaway scripts, or when a linter or formatter already enforces the answer:
run the tool and accept its output.

## Procedure

1. State the decision as one question ("how should a handler report a validation error").
2. Discover the repo convention, cheapest evidence first:
   a. Enforced rules: linter, formatter, type-checker and editor config files.
   b. Written rules: contributing guide, architecture decision records, docs folder.
   c. Neighbouring code: search for two or three existing instances of the same kind of thing,
      preferring recently changed files in the same module.
3. Classify what you found: consistent (one pattern), mixed (two or more, note which is newer and
   more common), or absent (no prior instance).
4. Find the ecosystem standard only as far as needed: the official language or framework style
   guide, the governing RFC or specification, the standard library's own usage, then one widely
   used reference project. Skip this step if the repo convention is consistent and sound.
5. Reconcile:
   - Repo convention consistent and sound: follow it, even if the ecosystem prefers otherwise.
   - Repo convention mixed: follow the newer or documented pattern. Do not add a third.
   - Repo convention absent: use the ecosystem standard in its simplest form.
   - Repo convention is a defect: follow the standard for the new code and report the defect.
     Do not migrate existing code unless asked.
6. A convention is a defect only if it causes a concrete failure: a security weakness, data loss,
   a correctness bug, a violated specification, or use of a removed or deprecated API. "Not how I
   would write it" and "not the modern style" are not defects.
7. Write the decision, cite one existing instance as the model, and implement to match it.

## Checks

- [ ] At least two existing repo instances were inspected, or absence was confirmed by search.
- [ ] The ecosystem source is primary (style guide, specification, standard library), not a blog.
- [ ] The decision cites a file in this repo as the model, or states that none exists.
- [ ] Any deviation from repo convention names the concrete failure that justifies it.
- [ ] The new code introduces no pattern that the repo does not already have, unless justified.
- [ ] Lint and format checks pass on the changed files.

## Output

```
QUESTION: <the decision in one line>
REPO CONVENTION: <consistent | mixed | absent> - <pattern>, e.g. <path:line>
ECOSYSTEM STANDARD: <pattern> - <source>
DECISION: <what will be done>, modelled on <path:line or "no prior instance">
REJECTED: <the alternative> because <reason>
DEFECT NOTED: <existing convention that causes <failure>, or none>
```

## Pitfalls

- Importing the ecosystem's current fashion into a repo that is consistent in an older style.
  Consistency is worth more than novelty to the next reader.
- Reading one neighbouring file and calling it the convention.
- Reading whole modules to find a pattern that one search would show.
- Calling a convention a defect to justify a rewrite.
- Fixing the defect everywhere in the same change. Report it and keep the diff small.
- Leaving the rejected alternative out. Without it the decision gets reopened in review.
