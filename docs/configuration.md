# Configuration and local data

## Sequential evidence in v0.7.2

Select `--progressive natural` or `--progressive forced` per run. There is no global default. The [checkpoint protocol](../skills/persona-swarm/references/progressive.md) specifies file limits, locators, decisions, accounting and retest rules. Decision records are private run data. Derived video windows live inside the same run under `windows/`. Exports include simulated responses which may quote the source. Keep them private and retain only as long as authorized.

## Optional video bundles in v0.7.1

Video is selected per run. No preset enables it. `video` reads reviewed basenames inside `.persona-swarm/evidence/` and writes a content-addressed directory there. A [video manifest](../skills/persona-swarm/schemas/video.schema.json) binds source hashes, consent, tool route, prepared channels, asset hashes and times in milliseconds. Keep files private, including copies in native bundles. Record the retention period before importing, verify the evidence directory is ignored, and remove media when no longer authorized. Existing runs need the bundle until finalization. Final reports regenerate from the frozen run without media. Reports may contain worker quotations and remain private.

## Resolution

The helper merges defaults, one selected preset, project overrides in `.persona-swarm/config.yaml`, then explicit run flags. Nested mappings merge. Lists replace earlier lists. A project file may be sparse. Use `validate_config.py --project PATH` to inspect the fully resolved and validated configuration. The [configuration schema](../skills/persona-swarm/schemas/config.schema.json) describes that resolved object.

Choose the preset with `product.type` or `--preset`. A flag selects a different base and product type for this run. Explicit project choices such as a cohort or task list remain in force. See the [six preset files](../skills/persona-swarm/presets). Each has a default audience, task, success criterion, roles and relevant tasks. Update the generated defaults with product-specific facts.

```yaml
version: 1
product:
  name: Pocket Pages
  type: mobile-app
  version: "0.1.0"
  stage: pre-launch
  audience: People comparing journals for a single phone
  task: Choose a plan for keeping a recoverable copy.
  success: Explain the next action, charge timing and backup location.
evaluation:
  mode: comprehensive
  language: th
  max_concurrent_agents: 6
  weights:
    privacy_trust: 2
personas:
  - type: buyer
    count: 2
    context: I need the full annual cost before signing up.
  - type: customer
    count: 2
  - type: brand
    count: 1
  - type: privacy-conscious
    count: 2
  - type: first-time-user
    count: 3
scenarios: [onboarding, usability, pricing, retention, brand-consistency]
memory:
  enabled: true
  reuse_personas: true
  compare_previous_run: true
output:
  formats: [markdown, json, html]
  generate_backlog: true
  generate_dashboard: true
safety:
  read_only: true
  allow_real_transactions: false
```

Choose `--bias standard`, `--bias strict` or `--bias adversarial` when starting an evaluation. This is a run option independent of the YAML cohort mode. New runs default to standard. Retest inherits the baseline level. A different level or a pre-0.3.0 snapshot requires a new baseline. [Review procedures](../skills/persona-swarm/references/anti-bias.md) explain the worker fields and separate adversarial review costs.

Use `full` or its alias `comprehensive` for the configured matrix. When requesting the configured mode, Codex reads `evaluation.mode`. Explicit commands take precedence. With a clear task and no depth requested the Skill starts with quick. A quick evaluation accepts one scenario. Focused commands choose their own scenario defaults. Repeat `--scenario` to specify a subset for other evaluations. Run `--language th` or `--language en` to override the project language. A retest uses the old cohort, assignments, criteria, rubric, weights and settings, with fresh evidence and optional version and language overrides. Supply `--product-version` to identify the new build. An omitted version is marked unspecified.

Weights are positive numbers keyed by the seven [rubric names](../skills/persona-swarm/references/scoring-system.md). Unspecified dimensions weigh one. Capacity is the lower of the runtime slots supplied by the operator and the configured positive ceiling. The CLI defaults to one slot. Do not mix native, single-agent and fixture runs when comparing outcomes.

Use one row per persona type and unique scenario names. Quote version numbers and dates. Invalid YAML, aliases, duplicate keys, unknown resources, unsafe modes, zero counts and unexpected fields are rejected. Only the read-only evaluation policy is supported. Preparing test data is the operator's responsibility. Remove secrets and identifying details before use. Pattern-based masking of common tokens, email addresses and phone numbers is only a secondary safeguard.

## Cohort planning

The following keys are optional. The sample budget is illustrative. Omit it for no local token limit.

```yaml
evaluation:
  mode: swarm
  default_agents: 30
  max_agents: 100
  max_concurrent_agents: 6
  response_tokens: 900
  moderate_tokens: 50000
  high_tokens: 150000
  very_high_tokens: 300000
  wave_size: 10
  quiet_waves: 2
  saturation_window: 10
  token_budget: 750000
```

| Mode | Without project persona rows | With project persona rows |
|---|---|---|
| quick | One per available core role in the preset | One per listed Buyer, Customer and Brand, or the first three roles if none are core |
| standard | 10, one per role | Allocate 10 using row counts as weights |
| full | `default_agents`, normally 30 | Exact row counts |
| deep | 50 | Allocate 50 using row counts as weights |
| swarm | 100 | Allocate 100 using row counts as weights |
| custom | Require `--agents N` | Exact row counts unless resized with `--agents N` |
| pricing, ux, brand | Preset roster, filtered by task eligibility | Project roster, filtered by task eligibility |

At 100 the built-in mix gives Buyer, Customer and First-time user 15 seats each, Power user, Price-sensitive and Privacy-conscious 10 each, Churned customer 8, Accessibility and Decision-maker 7 each, and Brand 3. When resizing, assign one seat per role if possible, then fill the largest gaps against proportional quotas. Ties use declaration order.

Use `generate --mode custom --agents 24` to preview the roster for `custom --agents 24`. The planner rejects an oversized cohort instead of truncating it. The cap is 100 persona identities per evaluation. Adversarial review adds five independent auditors outside this count. A retry uses the same identity and can add a worker start. The operator declares available subagent slots with `--capacity`. Each eligible worker handles all assigned scenarios for one identity.

The scheduler reserves an estimate for input, instructions and each task's reply. A positive `--token-budget` overrides the local limit. The ledger distinguishes estimated usage, worker totals supplied through `--tokens-used` and failed launches. Provider billing can differ. See [batch controls](../skills/persona-swarm/references/orchestration.md#pausing-and-resuming) for recovery.

Use [token planning](../skills/persona-swarm/references/planning.md) for `--preview`, threshold boundaries, the approval gate and shared study caps. The optional wave settings only affect explicit `--adaptive` runs. The advisory streak remains separate. See the [business protocol](../skills/persona-swarm/references/business.md) for the optional customer task fields and separate transaction sample.

## Signal and citation review

New evaluations freeze these optional settings before the first assignment. Use one exact location per criterion alias and one explicit proposition per business key. Verify the terms with the project owner where needed. The Skill never guesses which opposite wording should reverse a vote.

```yaml
evaluation:
  aliases:
    - {locator: Plans, from_key: charge-timing, to_key: renewal-date}
  business_claims:
    - topic: pricing
      key: fee
      subject: Plus fits the monthly budget.
      variants:
        - {key: cost, subject: Plus is within budget., orientation: same}
        - {key: fee, subject: Plus exceeds the monthly budget., orientation: opposite}
```

Use `review-draft --run ID` for [citation checks](../skills/persona-swarm/references/consensus-analysis.md) and candidate mappings. Optional `aliases` and `business_claims` at the root of the finish JSON add reviewed mappings without reopening the scheduler. Keep `citation_checks` in that JSON, separate from worker `citations`. The report preserves raw worker responses, operator decisions and a separate retrospective recount.

## Memory and exports

The target owns all data under `.persona-swarm/`. Initialization creates a local ignore file and missing briefs. Do not force-add this folder. Ignore rules cannot remove previously tracked content.

- With memory enabled, `personas/<id>.json` is the reusable profile library. Changed assumptions increment a revision. Turning off `reuse_personas` rotates the scenario context on regeneration while retaining role slots and increasing revisions. Turning off `compare_previous_run` stops automatic baseline selection.
- With memory disabled, new evaluations bypass the library and automatic baseline selection. Existing files remain untouched. IDs still describe local role slots. A matching spelling alone does not establish cohort equality. Explicit retests, comparisons and reports use saved snapshots.
- The run history is independent of the profile library. Each `runs/<date>_<sequence>/` keeps `manifest.json`, `context.json` (including the private brand brief), `agents/*.json`, `PERSONAS.json`, `FINDINGS.json`, `SCORECARD.json` and `evaluation.json`. Raw evidence files are referenced by path and digest. Treat the saved observations and HTML as sensitive.
- Markdown enables `SUMMARY.md`, `REPORT.md` and the comparison for a run with a baseline. `generate_backlog` adds `BACKLOG.md` when Markdown is selected. JSON adds `REPORT.json`. HTML and `generate_dashboard` together enable `DASHBOARD.html`. An empty formats array saves only internal records. An explicit compare request writes `comparisons/<older>--<newer>/comparison.json` and `COMPARISON.md`. Other pairs and raw records are preserved.
- Reports use the stored settings. Removing a product file or editing the current YAML does not alter an old report. Restoring an export requires the original internal records. Keep the entire run directory together. If writes are forbidden, do not initialize or start a run. A conversational review cannot provide saved artifacts, persistent memory or historical comparisons.

## User-controlled removal

Review the precise project path and back up permitted data first. To forget a profile, remove its chosen file in `personas/` and change the configuration if that slot should disappear. To remove history, delete the selected run directory and any comparison directories or later exports containing copied evidence. Check downstream reports for references. Deleting the entire local data directory also removes the config, briefs and custom resources. No background purge, sync or upload is performed by these helpers. Native workers receive the evidence passed to Codex under the user's runtime settings.

## Offline report assets

- Markdown includes `RADAR.svg` for a scored run and `BEFORE-AFTER.svg` when at least one dimension has a valid delta. Both `REPORT.md` and `COMPARISON.md` reference the comparison graphic. The separate compare command writes its own chart beside the comparison.
- The dashboard embeds bilingual SVG charts and the Latin and Thai subsets of [Google Sans](https://fonts.google.com/specimen/Google+Sans) under the [SIL Open Font License](../skills/persona-swarm/assets/fonts/OFL.txt). The HTML includes the license and makes no font requests. Filter menus use a shared keyboard-operable listbox. No web server or chart package is required.
- JSON continues to store the evaluation and unrounded score changes. Rebuilding charts never starts reviewers or changes scores.
