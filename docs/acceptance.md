# Persona Swarm acceptance record

## v0.8.0 Manager

The [v0.8.0 installers](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.8.0) bundle the v0.7.2 skill. The packages are unsigned and the Mac app has no Apple notarization. Clean-device checks, including macOS 13.3, remain open. Apply the [regression matrix](manager-evaluation.md#retest-manager-v080) to each build. Record results by commit and target, separating hosted checks from clean installations.

### Historical dev.1 results

The local Apple Silicon build of **0.8.0-dev.1** produced a DMG and an app bundle. The DMG passed disk image verification and SHA-256 comparison. macOS opened the app in a temporary home and reported its 1080 × 790 window. No Developer ID signing, notarization or public release has taken place. See the [evaluation plan](manager-evaluation.md) for the remaining checks.

| Scope | Evidence | Limits |
| --- | --- | --- |
| Apple Silicon payload | CPython 3.11.18 ran doctor, init and preview with an empty PATH in Thai and English. Both synthetic Pocket Pages scorecards matched the manual route exactly. | Offline fixtures only. These scores measure implementation parity. |
| File operations | Seven Rust tests passed in temporary directories. They exercised all three agent destinations, two product folders, an external Python, shared runtime retention, rollback, failed writes and preservation of edits. | No real agent installation was changed. |
| Codex discovery | An additional Rust integration test used Codex CLI 0.180.0 in a temporary account. Its app server listed the same enabled managed skill in both projects. The bundled interpreter passed doctor twice with an empty PATH. | This checks discovery and local execution only. No model inference or worker dispatch. Claude Code and Cursor discovery remain unverified. |
| Interface | Svelte type checks and the offline Chromium UI test passed. The bilingual guide was checked at desktop and mobile widths. | The UI test simulates Tauri responses. Clean-machine setup and observed user outcomes still need separate trials. |
| Other builds | See the [Manager workflow](../.github/workflows/manager.yml) for native jobs and artifacts by revision. | Hosted build checks and clean-device installation trials are separate. |

## 0.7.2 · Local verification

The macOS Python 3.11 suite passed 471 tests using the four-worker CI command. The [release notes](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.7.2) link to the separate hosted checks. The 44 [progressive cases](../tests/test_progressive072.py) include both media types, preview coverage across evaluation routes, all bias levels, budget admission, retries, changed sources, inaccessible items, voluntary exits, skipped checkpoints, forced exposure, interruption after freezing a decision and matched retests. The 100-person plans in this suite were offline previews. No workers were dispatched for those previews.

Local FFmpeg and FFprobe exercised sampled frames, WAV slicing and native video re-encoding with synthetic content. Chromium tested the English and Thai dashboard offline at 320 and 1,280 pixels with keyboard interaction. Ruff lint and formatting passed. The offline installer compared package files and ran doctor, init and generation for ten disposable client configurations. The compatibility check validated, regenerated and reviewed synthetic results from v0.4.0 through v0.7.1, including the v0.6.3 milestone, without changing evaluation JSON.

### Independent native smoke test

Each Pocket Pages run used a fresh Buyer, Customer and Brand worker. The retests preserved assigned profiles. The operator relayed each worker's current evidence in an isolated conversation and inspected the returned citations. All 12 native workers returned on their first assignment attempt.

| Fictional source | Protocol | Workers A + B | Checkpoints per worker A / B | Frozen decisions |
| --- | --- | --- | --- | --- |
| Markdown screen transcript | Natural | 3 + 3 | 5 / 4 | 27 |
| Sampled frames and timed transcript | Forced, two-second windows | 3 + 3 | 2 / 2 | 12 |

Both comparisons withheld numerical deltas. The document length changed and the second video window had different coverage. All four snapshots passed validation and regeneration preserved the exact evaluation JSON, Markdown report and dashboard. All six video workers cited both frames and timed text. This check did not measure continuous model playback, listening comprehension or human behavior. Natural exits and skips were exercised in offline tests. The native participants continued to the end.

## 0.7.1 · Local verification

The macOS Python 3.11 suite passed 427 tests, including 41 video cases. Ruff lint and formatting passed. The offline installer check compared Skill contents and ran doctor, init and profile generation in disposable projects for ten client IDs. The [release notes](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.7.1) link to the separate hosted checks. The compatibility check validated, regenerated and reviewed finalized synthetic reports from v0.4.0, v0.5.0, v0.6.0, v0.6.1, v0.6.2, the v0.6.3 milestone and v0.7.0 without changing evaluation JSON.

Local FFmpeg and FFprobe processed synthetic MP4, WebM and MOV inputs. Tests verified uneven frame timestamps, a silent PCM track, native clip copy integrity, missing-tool fallback and explicit-level failures. Additional cases covered consent, private inputs, tampering, mismatched citations, unsupported task timing, retest comparability and regeneration after media removal. Offline Chromium checked English and Thai tables, keyboard expansion and page width at 320 and 1,280 pixels.

A separate smoke test used short, silent Pocket Pages recordings and matching timed text prepared from the public example. Three isolated native workers assessed A. Three fresh workers with matched Buyer, Customer and Brand profiles assessed B. All six returned on their first assignment attempt and cited both sampled frames and transcript cues. Both records passed validation and the matched comparison ran. A separate host check returned all three expected stills for B at seconds zero, one and two. This verifies sampled visual evidence. Continuous model playback, listening comprehension and human behavior remain unverified.

## 0.7.0 · Local verification

The local suite passed 386 tests with the four-worker CI command on macOS and Python 3.11. Ruff lint and formatting checks passed. Synthetic Pocket Pages records covered all evaluation modes and bias levels, exact threshold boundaries, explicit approval, combined experiment budgets, retries, missing usage, five separately reserved reviewers, active reservations and recovery. A changed cap without an explicit resume failed validation. The documented mode estimates are recomputed from the fixture during testing.

In the business acceptance case a simulated customer understood the offer, passed the task, recorded a completed fixture journey and declined to buy. No transaction was inferred. The experiment tests excluded unknown values from matched shifts. A late objection and a conflicting check at an unchanged location each delayed adaptive stopping. Unknown responses, failures and missing scenario or segment coverage prevented premature stops. A matched retest kept the original contributing roster.

Offline Chromium exercised both languages, keyboard expansion and narrow layouts. Report regeneration preserved evaluation bytes. Local compatibility checks validated and rebuilt synthetic quick reports generated with v0.4.0, v0.5.0, v0.6.0, v0.6.1, v0.6.2 and the v0.6.3 checkout. Ten disposable client installs passed the packaging checks. No hosted CI, billing telemetry or human research was used for this local verification.

The 17 focused review tests cover equivalent and conflicting criteria, frozen rules versus retrospective recounts, explicit polarity inversion, genuine opposition, stable denominators, incorrect sources, unsupported amounts, stale decisions, missing scores, bilingual escaping and regeneration. Two assertions check the same concept from opposite directions. An equivalent signal allows a quiet wave. A dissenting signal extends the run.

A separate native smoke test used the fictional Pocket Pages A and B transcripts. A Buyer, a Customer and a Brand persona independently assessed version A. Three fresh workers returned version B with matched profiles. Each run used one task per person, standard bias and the business and adaptive options. Both ran to the three-person limit. The operator inspected excerpts and proposed aliases, recorded a supported citation in each review, validated the reports and generated the comparison. The study did not perform a backup or charge. These six responses are separate from offline fixture tests. Only the local host was exercised with native workers.

## 0.6.3 · Local verification

The local suite passed 345 tests. The fictional Pocket Pages case placed three clicks from two personas at one coordinate. It retained both clicks from one participant and all three evidence references. The same test separated incompatible devices, screen states, image digests and viewport sizes. Other cases covered missing frames and positions, timing order, unavailable and metered costs, tampering, invalid PNGs, symlinks, shared observations and duplicate references.

Offline Chromium exercised the bilingual journey controls, text table, keyboard navigation, paused playback, missing frames and narrow layouts. Rebuilding the opt-in export produced identical bytes and preserved the regular dashboard and evaluation. The existing dashboard also passed English and Thai checks for grouped thousands, zero, N/A, ratings and unchanged numeric JSON. Ten disposable client installs passed the packaging check. See [private replay](../skills/persona-swarm/references/visualization.md) for the separate authorization, review and retention steps.

## 0.6.2 · Local verification

The local suite passed 322 checks. Two overlapping offline Chromium contexts for fictional Pocket Pages chose different controls. Cookies and local storage stayed separate. Closing one context left the other usable. Negative tests covered stale reservations, surface reuse, changed paths, incompatible stop reasons, cleanup during a pause, invalid closure data, invalid execution modes and the retry ceiling. The 100-profile allocation test checks device coverage independently of native model support.

Reports from v0.4.0 through v0.6.1 passed validation. The Skills CLI installed matching files on ten disposable client targets. These checks establish package compatibility only. Native input permissions and isolation must be verified for each host. See the [session protocol](../skills/persona-swarm/references/autonomous.md).

## 0.6.1 · Local verification

All 304 automated tests passed locally. The 33 new checks cover the opt-in execution modes, worker-specific screen checks, blocked retries, shared evidence, strict direct access, capacity limits, action and time budgets, report regeneration and comparison across tools. A fictional offline Chromium test activates the local challenge and reads the result. A 100-persona fixture verifies scheduling and device allocation only. Neither test establishes support for a particular model or host.

On macOS arm64 with Python 3.11.15, three runs per configuration used identical sets of 304 test IDs. The median pytest duration fell from 23.15 seconds with three workers and work stealing to 15.01 seconds with four workers and the slow cases scheduled first. These local measurements exclude runner queues, dependency installation and other workflow steps. See [GitHub Actions](https://github.com/Dhanabhon/persona-swarm/actions/workflows/validate.yml) for hosted results.

## 0.6.0 · Local verification

All 271 automated tests passed locally with the three-worker CI command. Ruff lint and format checks passed. Fictional journeys cover the opt-in gates, source and outcome constraints, measured timing, missing evidence, screenshot validation, conflicting observations and regeneration. Offline Chromium checks cover English and Thai, keyboard access and narrow layouts. A PNG container check cannot determine whether the visible pixels are safe. Review redactions manually before import.

The isolated Codex request check in [compatibility](compatibility.md) verifies explicit invocation and exclusion from implicit discovery at the request boundary. It does not establish model compliance, desktop picker behavior or support on other hosts. Offline fixtures are engineering checks only.

## 0.5.0 · Local verification

The local suite passed 226 tests. Offline fixtures cover profile generation and similarity, attribute attribution, invalid population weights, small and missing segments, equal and weighted results, minority choices, repeated reasoning in English and Thai, and recomputation from saved inputs. Offline Chromium checks exercise both languages and narrow screens. A disposable project installation passed the skill validator and generated a cohort using the mobile example.

The weighting fixture changes the audience mix while keeping individual answers fixed. It checks the arithmetic and presentation. Population validity still depends on the source of the weights. See the [segment guide](../skills/persona-swarm/references/persona-generation.md#customer-segments).

## 0.4.0

The local suite passed 201 tests. Offline fixtures cover scenario warnings, redaction, invalid designs, blinded A/B assignments at all three bias levels, multi-factor comparisons, unknown observations and mismatched variants. The comparison dashboard was checked in English and Thai at 320, 390 and 1280 pixels. A previous v0.3.0 evaluation passed offline validation.

These checks verify the workflow. Scenario warnings are heuristic and require human review. See the [experiment guide](../skills/persona-swarm/references/scenario-intelligence.md) for interpretation and limits.

## 0.3.0

The local suite passed 191 tests in a fresh Python environment, including 30 combinations of three bias levels and ten routes (quick, standard, full, deep, swarm, custom, pricing, UX, Brand and retest). The route matrix uses offline fixtures. Ruff lint and formatting passed. The Skills CLI installed matching files on ten isolated client targets and successfully ran doctor, init and generate. These checks do not establish live model support in every client.

A separate adversarial evaluation used fresh native Codex workers on shared, read-only observations of a public website. All 100 persona assignments completed in 34 batches without skips or retries. Five other native workers reviewed the results independently. None cast persona votes. We checked the submitted evidence excerpts against the transcript, matched saved results to the inbox, validated the run and reproduced the scorecard. Offline Chromium checks covered Thai and English at widths of 320, 390 and 1280 pixels, the five reviewer notes and filtering to one persona. A prior 0.2.0 evaluation also passed offline validation.

This checks protocol execution. It does not measure how much bias was removed. The protocol can expose sensitivity to the task and shared sources even when all participants pass. No customer data or evaluation files are included.

## 0.2.0

The local suite passed 154 tests, including offline Chromium, chart exports, zero and missing scores, matched axes, menu interaction and language switching. Ruff lint and formatting passed. The Skills CLI smoke test installed identical files on ten isolated client targets and checked doctor, init and generation of 100 profiles on each.

Three fresh native Codex reviewers retested Pocket Pages B against a stored 0.1.0 baseline. All delivered valid results. Five matched axes showed both scores, and two axes remained unavailable. The [example](example-output.md) illustrates why the retest verdict was inconclusive despite the score change. English and Thai charts were checked against the underlying scores at 320, 390 and 1280 px.

## 0.1.0 historical results

Local verification on 22 December 2026 used Python 3.11.15, a fresh environment, isolated product directories and the installed Codex runtime. All product data was synthetic. The result labels below describe whether the **command** worked. A scoped INCONCLUSIVE product verdict can be the correct output of a successful evaluation.

## Release candidate checks

The final local suite passed 152 tests on macOS. The workflow groups passed 63 schema, runtime and configuration checks, 39 scoring and insight checks and 50 integration, portability and browser checks. Lint, formatting, actionlint and Skill Creator validation passed. See [GitHub Actions](https://github.com/Dhanabhon/persona-swarm/actions/workflows/validate.yml) for hosted results. The earlier milestones below record the suite sizes at the time of each check.

The [installer smoke test](../tools/check_install.py) used Skills CLI 1.12.1 with a local source. Ten isolated project installs matched the distributable file contents and passed doctor, init and generation. A separate fresh Codex installation created its own virtual environment, then evaluated Leaflet in quick mode. Three fresh native reviewers returned 12 text observations. All three responses were accepted, all five configured exports were written and validation passed. No private runs are included in the distribution. See [the client matrix](compatibility.md) for unverified host behavior.

## Scale verification

The expanded local suite passed all 129 tests in a clean Python 3.11.15 environment. The workflow groups passed 46 configuration and schema tests, 39 scoring and insight tests and 44 integration and browser tests. Ruff lint, formatting, actionlint, dependency checks and Skill Creator validation passed. Hosted Actions was not run.

| Route | Offline verification | Native exercise |
|---|---|---|
| quick | 3 core roles | Original mobile check below |
| standard | 10 roles, batched delivery in reverse order, reports and replay | No separate native run |
| full | 30 by default, preserve explicit cohorts | Original configured cohorts below |
| deep | 50 profiles, six-slot batches, reports and replay | No separate native run |
| swarm | 100 profiles, paginated offline dashboard | Leaflet |
| custom | 1–100, explicit lists, invalid counts and budget recovery | No separate native run |
| checkpoint, pause, resume | Saved state, modified inputs, crash recovery, capacity and budget changes | Leaflet, paused with 20 accepted and one active |

### Native Swarm result

On 22 December 2026, Codex ran [Leaflet](../examples/landing-page/README.md) with a single fictional offer and one concept-validation task. The operator started fresh native subagents with isolated instructions and reviewed every response. Each received a single role, task and rubric. Only the three Brand workers received the brand promise. No fixture replies entered this evaluation.

- 100 distinct profiles across 10 roles, 100 actual worker starts and 100 completions across 35 batches. Up to three subagents could run at once. One initial launch could not acquire a slot. The operator recorded it as unstarted and retried that assignment. Final failures and skips were zero.
- The operator paused after 20 accepted responses with one active assignment and resumed the same run. The provisional trend used raw keys. After equivalent keys were reviewed, the final 35 responses added no new finding. The operator completed the full cohort.
- 407 cited observations matched the supplied text. The 97 non-Brand responses and all three Brand responses passed offer comprehension and next-step identification. No directly opposing criterion checks were observed. Decisions to try or defer still differed. Seven issues remained after grouping, six P2 and one P3. The scoped verdict was GO at 7.67/10. Later screens, purchases and actual customer behavior were outside scope.
- The local estimate was 391,956 tokens against a 750,000 limit. The runtime supplied no metered totals. This run started before overlong response accounting and the additional snapshot digest were added. Separate offline tests cover both changes.
- A fresh installation then replayed the same 100 unmodified worker replies in fixture mode, with zero additional worker starts. All scores, findings, scenario outcomes and individual results matched. The revised estimate including response overages was 431,271 tokens. The replay paused and resumed after 30 results.
- The installed helper validated the final run from a different working directory. All 100 inbox responses matched their saved results. All 307 internal JSON files retained their hashes after export. A second regeneration left all 312 files identical, including exports.
- Offline Chromium at 360 and 1280 px showed all 35 schedule rows. Keyboard pagination reached all 100 responses. The Brand filter returned three. Both languages fit the viewport with no external requests or page errors.

The original records for eight native runs were separately loaded and revalidated with the expanded implementation. The sections below preserve the original results and test counts.

## Original command checks

The CLI opens work and processes results. Codex operators read the installed skill, called its helpers and dispatched real, independent workers. A second operator exercised the project setup and offline prompts. These checks exercised skill behavior and local discovery. They did not automate the desktop prompt picker.

| Command | Offline helper coverage | Codex exercise | Native worker starts | Result |
|---|---|---|---:|---|
| init | Idempotence, inputs, missing briefs and isolated install | Fresh SaaS target, existing mobile target | 0 | PASS |
| generate | Stable revisions, custom roles and memory switches | Five SaaS profiles and three journal profiles | 0 | PASS |
| quick | One scenario, one participant per core role | Mobile app, Buyer, Customer, Brand | 3 | PASS |
| full | Complete matrix, eligibility and queue limits | Pocket Pages A and Paper Counter A | 4 | PASS |
| pricing | Pricing-only route and independent twelve-month arithmetic | Lantern, Buyer | 1 | PASS |
| ux | Default tasks and explicit onboarding flag | Pocket Pages, Customer | 1 | PASS |
| brand | Brand-only role and absent benchmark | Pocket Pages, Brand | 1 | PASS |
| retest | Baseline guard, snapshots, changed evidence and resolution | Pocket Pages B and Paper Counter B with fresh workers | 4 | PASS |
| compare | Explicit IDs, compatible pair selection, unmatched cells and history | Mobile and store pairs, inspected changes | 0 | PASS |
| report | Stored settings, output switches, regeneration, raw hashes | Rebuilt from validated saved runs | 0 | PASS |

**Native total.** Eight evaluations, 14 independent worker starts, 14 completed assignments, four ineligible role skips, zero worker failures. Engineering and operator agents are excluded. Native work used shared read-only transcript or offer evidence. It did not operate a live product. A separate offline fixture scheduled ten personas, enforced a six-slot cap and completed all ten with zero native workers. Negative fixtures covered unavailable dispatch, bad worker JSON, a failed retry, partial reporting, failed runs and disabled memory.

## Evidence and interpretation

- Pocket Pages A had two merged P1 issues. B documented automatic renewal and cancellation. The original trial disclosure issue was resolved with explicit checks. The absent Backup setup step remained unverified. A separate observation on the Backup screen was new. The pricing dimension changed by +5.00. The overall delta stayed N/A because the contributing ease-of-use ratings changed. The run was complete, and the evidence for recommending recovery was inconclusive.
- Lantern A cost THB 17,880 and B cost THB 17,184 for twelve months. The listed difference was THB 696. The simulated buyer deferred until the payment and exit terms could be checked.
- Paper Counter showed shipping on Product in A and in Cart in B. Both totals were THB 310 for a THB 300 budget. The task concerned cost visibility before confirmation. The delayed disclosure was a new issue. No order or real abandonment was observed.

## Local gates

| Gate | Evidence | Result |
|---|---|---|
| Skill packaging | Fresh copy outside repository, spaces and Thai paths, existing destination preserved, relative links, metadata, Skill Creator validator, Codex app-server skills list reported repo scope and enabled | PASS |
| Configuration and schemas | 19 tests, six complete presets, 10 roles, nine scenarios, bad YAML, unknown keys and types, revisions, custom files | PASS |
| Scoring and comparison | 24 tests, hand-computed means, score zero and N/A, conflicts, all four verdicts, changed scope and weights, five statuses and recurrence | PASS |
| Offline integration | 22 tests covering the ten routes, exports, concurrency, raw data integrity, path restrictions, browser and examples | PASS |
| Dashboard | Offline Chromium, 320 to 1280 px, English and Thai, keyboard, filters, empty results, long text, literal HTML and evidence disclosure | PASS |
| Reproduction | 66 internal JSON files unchanged by export regeneration across all eight native runs. Separate comparison files left original data intact | PASS |
| Workflow | Local Ruff checks, actionlint and all 65 pytest cases passed | PASS |
| Hosted GitHub Actions | No remote run requested or triggered | NOT VERIFIED |

See [the exact commands](../CONTRIBUTING.md). Reproduce model behavior separately with the example instructions. Workers can make different judgments on a repeat evaluation. Retain verified observations and explicit checks when interpreting those differences.
