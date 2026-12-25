# Retest and compare

For a [progressive run](progressive.md), repeat the evidence type, mode and video window width with a new source. Use fresh contexts. Inspect actual exposure before comparing scores. Different checkpoint sequences for a matched contributor suppress numerical deltas.

Pick a completed baseline before opening the next run. Confirm the product,
version and availability of fresh sanitized evidence. Retest carries forward
the assigned cohort and revisions, scenario start, job, pass conditions and
rubric. Keep the baseline immutable. A changed product decision or rubric
needs a fresh evaluation and an explicit account of changed scope.

Retest inherits the baseline's anti-bias level. An explicit `--bias` must
match. Start a fresh baseline for a different level or a legacy run without
a recorded level. Keep earlier snapshots for offline reporting.

Blind workers to previous verdicts, issue lists, proposed solutions, expected
results and each other's output. Give them the original tasks, neutral
criterion definitions and new evidence. With the new answers in hand, the
orchestrator can reconcile equivalent stable keys and locators to the same
original criterion. A key match requires the same cause and step. Never
invent a passing check or transfer a result between personas. Capture each
explicit criterion test with evidence, even when it passes.

| Finding status | Evidence requirement |
|---|---|
| `resolved` | All affected persona and scenario pairs have an explicit passing check against the same criterion at the same locator. No contrary check remains. |
| `persists` | Same finding still present without higher severity, or new check explicitly fails. |
| `regressed` | Severity increased or an issue returns after a documented passing retest in comparable history. |
| `new` | Newly observed issue without a matched prior occurrence or verified recurrence. |
| `unverified` | No comparable test or incomplete coverage of the original affected path. |

Compare like product, scope, evaluation kind, cohort, tasks, assignment pairs,
rubric and score units. Delta is newer minus older. Show a dimension delta
only with matched, non-null contributing pairs. Changed contributors, task coverage, methods, business or adaptive protocols and weights suppress unsupported deltas. An adaptive retest inherits its protocol and locks the original contributing prefix, including a baseline stopped by verified saturation. Never append extra profiles to complete the maximum roster. Missing ratings, changed coverage or changed criteria
cannot demonstrate improvement. Distinguish an evidence change from a
product change. State simultaneous changes and order effects.

Compare and report operate from stored snapshots without running workers or
reading the current product. For an absent or failed baseline, identify a
valid completed run or run the initial evaluation first. Never backfill
historical data from the current configuration.

## Read the Before/After radar

The dashed line with square markers shows the baseline. The solid line with
circles shows the later run. Read values from left to right, on a 0–10 scale.
Only dimensions with a valid delta appear. A gap indicates unavailable or
unmatched evidence. A measured zero appears at the center. Without any
matched axis, use the written limitations and finding history alone.
Keep `BEFORE-AFTER.svg` next to `COMPARISON.md` when sharing an offline export.

For [video evidence](video.md), keep the preparation route and available channels fixed. Record the actual citations for each matched task. If someone only reads captions on the second run after citing frames on the first, withhold score differences. Do not treat moving an event to a new timestamp as a verified fix.
