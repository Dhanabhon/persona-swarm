# Leaflet · 100 independent reviewers

This fictional offer is a single text screen. The participant brief contains the entire screen. Only Brand receives the promise. There is no separate answer key or live service.

In an activated environment with [the project dependencies](../../README.md#first-evaluation), create an empty project from the repository root.

```sh
PROJECT="$(mktemp -d)"
python install.py --project "$PROJECT" --example landing-page
echo "$PROJECT"
```

Open that project in Codex. Preview the roster without starting workers.

```text
$persona-swarm generate --mode swarm
```

To run the full evaluation, send the following in Codex. The budget is an illustrative local estimate. A hundred native workers can use substantial time and tokens.

```text
$persona-swarm swarm --scenario concept-validation
Use fresh native subagents in batches. Use at most three available worker slots. Review the supplied Offer text only. Check all observations against the supplied material before accepting them.
```

To try a smaller cohort, use `$persona-swarm standard` or `$persona-swarm custom --agents 12`. The same scenario applies.

A complete Swarm run should cover 100 distinct profiles, 97 non-Brand and three Brand. Check the assignment ledger for starts, retries and skips. Verify the two visible buttons and offer terms in each cited excerpt. Treat later screens, billing, device storage and actual purchase behavior as unverified. Outcomes, issues and priorities can vary. Use the [operator controls](../../docs/getting-started.md#manage-a-longer-evaluation) to pause and resume the same run.
