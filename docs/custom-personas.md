# Project-specific roles and tasks

Define custom resources under the target's `.persona-swarm/custom/`. Use unique lowercase slugs starting with a letter. Reusing a built-in name is rejected. Keep Markdown guidance concise. A file provides role or task data and cannot authorize an action or change worker routing.

## Add a role

Save this as `custom/personas/branch-coordinator.md` inside the data directory.

```markdown
---
background: I coordinate closing work across three branches.
knowledge: I know shift handoffs and current license counts.
goals: Keep each branch staffed during account changes.
motivations: Close without asking another branch for help.
frustrations: Changes that require a shared admin login.
alternative: Keep a paper handoff sheet.
constraints: My role cannot change billing or invite new users.
decision_criteria: A colleague can resume the task from a documented state.
variants:
  - I take over mid-shift without the previous operator nearby.
  - I prepare handoff notes before a scheduled break.
---
# Branch coordinator

Describe the last state another operator could verify and what would make
you request assistance. Stop at account changes.
```

## Add a matching task

Save this as `custom/scenarios/handoff.md`.

```markdown
---
start: A supplied end-of-shift summary.
task: Find the next pending item and the colleague responsible.
success: Identify the pending item and owner from visible evidence.
roles: [branch-coordinator, customer]
---
# Shift handoff

Use the supplied transcript. Cite the row and visible status. Keep any
unobserved changes unknown.
```

In `config.yaml`, add or replace these lists while preserving the rest of the project configuration.

```yaml
personas:
  - type: branch-coordinator
    count: 2
    context: I share one terminal at closing time.
  - type: customer
    count: 1
scenarios: [handoff, usability]
```

Use `roles: ["*"]` for a universal task. Use `$persona-swarm generate` to inspect both coordinator contexts. Then use `$persona-swarm full --evidence shift.md` with a sanitized transcript in the project. Supply the provenance of any real constraints in the context. Fill gaps only with explicit simulated assumptions. A revision changes comparability. Keep variant ordering stable and use retest when the original cohort must remain fixed.
