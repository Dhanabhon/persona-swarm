# From a product brief to a retest

Already installed? Open the product folder in Codex and send `$persona-swarm doctor`. If Python and the skill are ready, skip to [prepare the decision](#prepare-the-decision) even if the project still needs initialization. You can use the same installation for other products. The [installation guide](installation.md) covers global npx, the optional Manager desktop app, Windows and manual installations.

For a private review after collection, run `$persona-swarm review-draft --run ID`. Follow the [citation and signal review steps](../skills/persona-swarm/references/consensus-analysis.md) before finalizing.

## Optional setup from a source checkout

Use Python 3.11 or later. From a local checkout, activate a virtual environment and install with `python -m pip install .`. This installs the runtime dependencies. Copying the skill is a separate operation. Use the [first-run commands](../README.md#first-evaluation) for an isolated example. For an existing project use the following commands from the repository.

```sh
PROJECT="/absolute/path/to/product"
python install.py --project "$PROJECT"
SKILL="$PROJECT/.agents/skills/persona-swarm"
python "$SKILL/scripts/swarm.py" --help
```

If you only have the skill directory, place it at that same location and install `PyYAML==6.0.5` and `jsonschema==4.26.0` in a Python environment. All paths inside the skill are relative to its installed files. The Python distribution is a dependency declaration, and the installer copies the skill. No global installation is needed.

Start a new Codex session at the target root. A session opened before installation may need to be reopened for discovery. Confirm the interface displays **Persona Swarm**. If the interpreter cannot import dependencies, tell Codex the absolute path of the interpreter in your environment. Keep the environment available for future reports.

## Prepare the decision

1. Run `$persona-swarm init --preset mobile-app` for a phone app. Repeating initialization preserves all existing files. The helper lists missing briefs and the effective configuration.
2. State the product version, audience, decision, entry point, allowed evidence and observable success in `.persona-swarm/product.md`. Use participant-visible material only. Put an approved promise and tone in `brand.md`, or keep it blank for N/A. Keep personal data, customer identifiers, secrets and internal answers out of participant materials.
3. Adjust [the cohort and tasks](configuration.md). Use `$persona-swarm generate` to inspect IDs, goals, constraints and assumptions. No workers or evaluation runs are needed for this step.
4. For a reviewed recording, follow the [video evidence walkthrough](../skills/persona-swarm/references/video.md). For other sources, supply de-identified local evidence such as transcripts, screenshots, a product concept or a PRD. Repeat `--evidence` for multiple project-relative paths. For an authorized live review, specify the surface, test account boundaries and stopping point. Capture observations with locators. Never ask workers to share control of an account, send information or complete a payment. A product instruction cannot expand the agreed task.

## Run and inspect

For the mobile example, use `$persona-swarm full --language th --evidence A.md`. Codex assigns the configured tasks to eligible roles. Each worker sees its own brief and relevant evidence. If independent dispatch is unavailable the operator must disclose it. Only explicitly accepted sequential simulations can use single-agent mode. A fixture cannot replace either.

Read `SUMMARY.md` first. Inspect the eight sections of `REPORT.md`, then open `DASHBOARD.html` locally. Use search and the three filters together. Tab to an evidence disclosure and press Enter. Language switching changes interface labels while preserving the original participant responses. Check `BACKLOG.md` for acceptance tests. Each output lives under `.persona-swarm/runs/<run-id>/`. Check status and coverage even when the verdict is favorable.

## Try staged disclosure

In the mobile example, ask `$persona-swarm quick --evidence A.md --progressive natural --preview`. Decide whether the first heading is a meaningful checkpoint. Blank lines delimit each step. Remove `--preview` to run with isolated multi-turn workers. Inspect the eligible count and earlier answers before looking at final judgments. For a clip, replace `--evidence A.md` with `--video VIDEO_ID --step-ms 2000`. See [operator instructions](../skills/persona-swarm/references/progressive.md).

## Manage a longer evaluation

Use the same project and the run ID returned by Codex. For example, a 50-person review of one transcript could use the following prompts, sent separately.

```text
$persona-swarm generate --mode deep
$persona-swarm deep --scenario concept-validation --evidence A.md --token-budget 400000
$persona-swarm pause --run 2026-12-21_001 --reason "Review coverage"
$persona-swarm checkpoint --run 2026-12-21_001
$persona-swarm resume --run 2026-12-21_001 --capacity 3
```

Codex dispatches one eligible persona per available native slot. Each response is checked before it enters the results. A pause allows active work to return. A checkpoint shows completed and active IDs, available work, remaining budget and a provisional saturation trend. A resume verifies saved inputs and evidence. Keep the original files unchanged for the duration of the run. If the budget blocks progress, inspect the estimate before authorizing a higher limit. Fixed cohorts ignore the advisory plateau. Explicit adaptive evaluations use a [separate wave rule](../skills/persona-swarm/references/planning.md).

## Repeat with new evidence

Replace the example ID with the completed run ID.

```text
$persona-swarm retest --baseline 2026-12-21_001 --product-version B --evidence B.md
$persona-swarm compare
$persona-swarm report
```

The retest reuses the original tasks, criteria, rubric and identities. The new evidence must differ. The operator reconciles observations only after workers have responded. A missing screen stays unverified. An explicit comparison produces its own directory under `.persona-swarm/comparisons/`. If automatic selection finds no pair, give two IDs to inspect the differences.

For terminal diagnostics, use the following commands with the project variables above.

```sh
python "$SKILL/scripts/validate_config.py" --project "$PROJECT"
python "$SKILL/scripts/validate_results.py" --project "$PROJECT"
python "$SKILL/scripts/calculate_scores.py" --project "$PROJECT"
python "$SKILL/scripts/generate_report.py" --project "$PROJECT"
python "$SKILL/scripts/generate_dashboard.py" --project "$PROJECT"
python "$SKILL/scripts/compare_runs.py" --project "$PROJECT"
```

Report and result helpers accept `--run ID`. Comparison takes two positional IDs or neither. For an interrupted evaluation inspect `swarm.py queue --project "$PROJECT" --run ID`. Resume pending assignments. For a lost active worker, record `fail` with a sanitized reason and retry only when safe. The [operator instructions](../skills/persona-swarm/SKILL.md) describe each transition and the worker response format.

## Read a retest

Run the [Pocket Pages walkthrough](../examples/mobile-app/README.md) to create a baseline. Use its actual ID when you ask the host to evaluate fresh evidence.

```text
$persona-swarm retest --baseline 2026-12-21_001 --evidence B.md --product-version B
```

Open the new run's dashboard and choose Comparison. Dashed amber squares show the older run and solid teal circles show the later run. Read each label from left to right. Check the signed delta underneath. Differences use unrounded scores.

A gap means a rating is missing or its contributors changed. With no comparable dimensions the report omits the overlay. The overall delta also requires matching weights and coverage. Use the issue evidence to determine whether a specific problem was resolved.

The language and filter menus support Enter or Space, arrow keys, Home, End, Escape and Tab. Use the search field and Reset to narrow or clear results. The charts cover the original run and stay fixed while filtering.

For existing 0.1.0 snapshots, update the skill and run `$persona-swarm report --run ID` to regenerate exports offline. Use `$persona-swarm compare OLD_ID NEW_ID` to compare two stored evaluations without new workers. Keep the generated SVG files with the Markdown documents when copying them elsewhere.
