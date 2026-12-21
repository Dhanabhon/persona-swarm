# Issue triage

Use the evidence at the named step. Keep severity (impact), priority (when
to act), confidence (strength of support) and reporter count independent.

| Level | Severity anchor | Default response |
|---|---|---|
| P0 | Critical loss, unintended disclosure or another severe hard-to-reverse outcome | Stop on confirmation. Verify a suspected risk immediately using safe evidence. |
| P1 | Core task blocked or severely compromised with no acceptable path | Resolve or verify before proceeding in scope. |
| P2 | Material friction with a viable workaround | Plan a fix and test the workaround. |
| P3 | Minor wording, discoverability or polish issue | Improve when convenient and guard existing strengths. |

Use the same P0–P3 labels for priority. Explain urgency through impact and
acceptance criteria. A severe hypothetical risk gets urgent verification
priority and an explicit safe test. Avoid recreating harmful side effects.

Use `confirmed` for a reproducible observation supported by direct evidence,
`hypothesis` for an inferred consequence, and `verify` for an open check with
a concrete signal. Confidence is `high` for direct, unambiguous evidence,
`medium` when context limits interpretation and `low` for weak or indirect
support. An unverifiable claim belongs in unknowns. A missing screenshot
alone cannot establish that a feature is absent.

For each issue include the affected task, specific user impact, a feasible
solution, an observable acceptance criterion and a repeatable safe retest.
A clean result can have an empty issue list.
