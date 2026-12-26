# Persona Swarm roadmap to v1.0.0

**[Manager v0.8.0](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.8.0) · Skill v0.7.2** · [Release history](CHANGELOG.md) · [Verification record](docs/acceptance.md)

The goal for v1.0.0 is a repeatable product evaluation process with published evidence of where simulated findings agree with human observations and where they diverge. We plan to keep the limit at 100 personas while improving the quality of the evidence.

## What ships today

[Manager v0.8.0](docs/installation.md#optional-persona-swarm-manager) offers per-account desktop installation on macOS, Windows and Linux. Its installers are unsigned. The skill, its evaluation logic and existing installation routes stay at v0.7.2.

v0.7.2 adds opt-in [progressive disclosure](skills/persona-swarm/references/progressive.md) for shared video and plain-text documents. Each participant records a decision before the next checkpoint opens.

v0.7.1 introduced optional video evidence and local capability checks. English and Thai reports show which channels workers cited and when each observation occurred.

Evaluations include token previews, optional business analysis and adaptive waves. Reviewers can trace claims to worker excerpts and replay journeys privately using reviewed frames.

Persona Swarm lets workers choose their own paths to a shared goal in isolated sessions. It supports opt-in Computer Use with per-worker capability checks and reports the method each worker actually used. It supports mobile and desktop journeys with evidence for individual actions, timing and stop points. Persona Swarm also includes audience segments, profile similarity checks, repeated reasoning checks and optional population weighting. It supports 1–100 personas, native worker orchestration, three anti-bias levels, evidence-based scoring, English and Thai dashboards, and matched retests with radar charts. Adversarial runs add five independent reviewers who do not vote. See the [current commands](README.md#prompt-guide) and [supported clients](docs/compatibility.md).

## Proposed milestones

The following milestones are proposals. The estimates assume continuous development and roughly **2–4 months** overall. Recruiting participants and collecting human observations could extend that range. Release decisions depend on the [readiness criteria](#v100-readiness-criteria).

| Version | Focus | Estimated effort |
| --- | --- | --- |
| v0.4.0 | Scenario intelligence | Released |
| v0.5.0 | Persona diversity | Released |
| v0.6.0 | Behavioral evaluation | Released |
| v0.6.1 | Native Computer Use & Capability Detection | Released |
| v0.6.2 | Autonomous Journey & Session Isolation | Released |
| v0.6.3 | Journey Visualization, Heatmap & Replay | Included in v0.7.0 |
| v0.7.0 | Business intelligence, token awareness and adaptive sampling | Released |
| v0.7.1 | Video Evidence & Capability Detection | Released |
| v0.7.2 | Temporal Persona Evaluation · Progressive Disclosure for Video & Documents | Released |
| v0.7.3 | Video Intelligence & Experiments | Planned |
| v0.7.4 | Document Evidence & Capability Detection | Planned |
| v0.7.5 | Reader Personas & Reading Behavior | Planned |
| v0.7.6 | Reader Intelligence & Comprehension | Planned |
| v0.8.0 | Optional Persona Swarm Manager and human validation | Manager released · research estimate 4–8 weeks |
| v0.9.0 | Release candidate | 1–2 weeks |
| v1.0.0 | Stable release | After validation |

## Official Primary Case Study

Starting with v0.4.0, [Shor10](docs/case-studies/shor10/README.md) is the Official Primary Case Study. We will revisit the same product across releases to check which changes improve the evaluation method. The studies below are planned work.

| Milestone | Study question |
| --- | --- |
| v0.4.0 | Does changing one task constraint change the conclusion? |
| v0.5.0 | Do differences between audiences persist when they receive the same evidence? |
| v0.6.0 | Which predicted obstacles appear during an observed link creation task? |
| v0.6.1 | Which workers can actually control an isolated screen, and which must stop or use shared evidence? |
| v0.6.2 | Which paths do independent workers choose without a scripted sequence? |
| v0.6.3 | Can a reviewer reconstruct an action and distinguish repeated clicks from separate participants? |
| v0.7.0 | Can the report distinguish understanding a plan from choosing to pay for it? |
| v0.7.1 | Which observations survive when a worker can only read the transcript? |
| v0.7.2 | What does a persona understand before a later scene or paragraph reveals the answer? |
| v0.7.3 | Which messages change between two clips with a matched audience? |
| v0.7.4 | Which instructions remain verifiable after document extraction loses a diagram? |
| v0.7.5 | Where do first-time and returning readers choose to skim, revisit or stop? |
| v0.7.6 | Can readers apply the instructions to a new task without hints? |
| v0.8.0 | Can a fresh installation reproduce the same frozen scores? Separately, which findings do people confirm, contradict or add? Which changes help, cause harm or remain uncertain? |
| v0.9.0 | Can a matched retest detect a known change without reporting changes elsewhere? |
| v1.0.0 | What did the method get right, what did it miss and where does it apply? |

Keep product-specific assumptions out of the core engine. Test other product categories separately and exclude Shor10 from the held-out benchmark because it informs development. The [publication policy](docs/case-studies/shor10/README.md#publication-policy) applies at every milestone, including v1.0.0.

## Milestone details

### v0.4.0 · Scenario intelligence

**Released** · [Try the scenario audit and matched experiments](skills/persona-swarm/references/scenario-intelligence.md)

Review the question before starting workers. A strict deadline can determine a decision even when the study is meant to test price comprehension.

- Flag leading questions, hidden assumptions, unrealistic constraints and requirements that force one outcome.
- Show the original brief alongside suggested variations. Preserve the original for audit.
- Support A/B tests, sensitivity analysis and a comparison dashboard that shows what changed, what stayed fixed and which conclusions shifted.

**Acceptance example** — Compare campaign durations below, at and above a plan limit with matched profiles. For each duration, vary the timing tolerance separately. Report advertised plan limits, visible options, verified behavior and simulated decisions in separate fields. Leave untested behavior unknown.

### v0.5.0 · Persona diversity

**Released** · [Configure audience segments and check weighting](skills/persona-swarm/references/persona-generation.md#customer-segments)

- Vary behavior, purchasing power, cultural context, digital literacy, risk tolerance and technology adoption.
- Detect similar profiles and repeated reasoning. Preserve genuine agreement and minority views.
- Support customer segments and optional population weighting. Identify the source of every weight and distinguish researched attributes from simulated assumptions.

**Acceptance example** — Show how a weighted result differs from the unweighted result and which assumptions drive the difference. Flag duplicate profiles before dispatch.

### v0.6.0 · Behavioral evaluation

**Released** · [Journey protocol](skills/persona-swarm/references/orchestration.md#behavioral-evaluation)

- Extend browser-based evaluation across mobile and desktop journeys with task completion, elapsed time, click paths, friction and abandonment points.
- Attach redacted screenshots to relevant steps. Distinguish actions performed by a worker from shared observations and simulated intentions.
- Preserve read-only defaults and explicit stop points for submissions and transactions.

**Acceptance example** — Reconstruct a journey from its evidence. A worker who only read a transcript receives no measured completion time.

### v0.6.1 · Native Computer Use & Capability Detection

**Released** · [Control protocol](skills/persona-swarm/references/orchestration.md#computer-use)

- Discover host tools and available isolated surfaces separately from worker capabilities. Verify each new attempt on a harmless local screen before product access.
- Route explicit requests to screen control, browser automation, shared evidence or simulation. Preserve the requested mode, actual route, device and fallback reason. Reject silent substitution under `--require-direct`.
- Keep the skill portable. Use the host's tools, action limits and authorized target. Stop before external writes.

**Acceptance example** — An operator can see a browser but one worker cannot. Its failure or fallback is visible and contributes no direct time or clicks.

### v0.6.2 · Autonomous Journey & Session Isolation

**Released** · [Session protocol](skills/persona-swarm/references/autonomous.md)

- Support goal-driven exploration, independent session allocation and cleanup, bounded retries and early voluntary exit.
- Compare different paths to the same goal without sharing previous results. Separate mandatory stops from abandonment.

**Acceptance example** — Two workers can take different routes without sharing session state. Closing one session leaves the other intact.

### v0.6.3 · Journey Visualization, Heatmap & Replay

**Included in v0.7.0** · [Reviewed frame protocol](skills/persona-swarm/references/visualization.md)

- Use opt-in, reviewed frames for a journey map, heatmap, funnel and replay. Group positions only across compatible screens and viewports.
- Show missing frames, timing scope, measured costs when available and an accessible text alternative. Keep private artifacts local.

**Acceptance example** — A reviewer can replay a redacted sequence and reconcile unique participants with total clicks, including a repeated action.

### v0.7.0 · Business intelligence

**Released** · [Business evidence](skills/persona-swarm/references/business.md) · [Token awareness and Adaptive Swarm](skills/persona-swarm/references/planning.md)

- Show current assignment, reviewer and token estimates before dispatch. Enforce configurable warnings, approval and explicit caps. Reconcile active reservations, attempts, missing measurements and non-voting reviewer usage.
- Keep adaptive selection optional. Start with up to ten eligible profiles and use evidence, conflicts and segment–scenario coverage to decide whether to expand. Record wave costs and reasons. Preserve fixed cohorts for matched tests.
- Freeze equivalent criteria at exact locations before sampling and report the effect of later mappings without rewriting the stop.
- Reconcile business propositions with explicit direction, preserve genuine opposition and inspect claim-level citations against observations.
- Compare competitors, pricing experiments, conversion funnels, feature demand, customer objections and churn risks.
- Separate usability, perceived value, purchase intent, willingness to pay and observed transactions.
- Prioritize opportunities by supporting evidence and uncertainty. Pair each recommendation with a measurable real-world test.

**Acceptance example** — A persona can understand a paid offer, complete the task and decline to buy. The report preserves all three outcomes without estimating sales from simulated votes.

**Additional checks** — An oversized plan cannot dispatch without approval or exceed a specified admission limit. A late dissenting objection delays saturation even at an unchanged location. An interrupted run retains its reservations. A matched retest never fills an early-stopped cohort with new contributors.

### v0.7.1 · Video Evidence & Capability Detection

**Released** · [Video evidence protocol](skills/persona-swarm/references/video.md)

- Prepare reviewed local clips or timed transcripts on request. Check local tools and record the host capabilities separately from what each worker actually cited.
- Support transcript, sampled frames, audio and native video routes. Freeze a timestamped, fingerprinted timeline and disclose gaps. Keep media out of reports.
- Integrate shared video evidence with existing modes, budget previews and bilingual reports. Require consent and redaction before processing.

**Acceptance example** — A transcript reader can cite a cue, cannot claim a visual observation or a measured journey, and can regenerate a report without the clip.

### v0.7.2 · Temporal Persona Evaluation

**Released** · [Progressive disclosure protocol](skills/persona-swarm/references/progressive.md)

- Share video windows and document paragraphs through the same checkpoint flow. Freeze each decision before introducing the next segment to reduce hindsight bias.
- Separate natural exits from forced completion. Record early understanding, simulated interest, skip reasons and evidence access per attempt.
- Show eligible and missing counts at each checkpoint. Keep retry history and withhold matched score deltas when exposure changes.

**Acceptance example** — A persona that stops before a reveal cannot cite the later message. Report the number still eligible at every checkpoint.

### v0.7.3 · Video Intelligence & Experiments

- Add marketing and product demo tasks, timestamp navigation, simulated retention and mode-specific radar charts.
- Compare matched A/B cohorts in isolated contexts. Preserve uncertainty, minority views and modality coverage.

**Acceptance example** — A matched comparison traces a changed claim to both clips and labels simulated decisions separately from measured viewing data.

### v0.7.4 · Document Evidence & Capability Detection

- Extend the text route to consented articles, books and manuals. Detect local PDF, EPUB, DOCX and optional OCR support. Separate original layout, extracted text and operator-provided excerpts.
- Freeze edition, section, page or paragraph anchors, reading order and extraction gaps. Keep private text local. Require a reviewed accessible copy when extraction is unavailable.

**Acceptance example** — Text-only access to a manual cannot support a claim about an unseen diagram. A missing page remains visible in coverage.

### v0.7.5 · Reader Personas & Reading Behavior

- Model reading goals, prior knowledge, language needs and accessibility without stereotypes. Support sequential reading, skimming, revisiting previously disclosed passages and voluntary exits.
- Preserve first impressions before revisits. Separate simulated intentions, actual navigation and unavailable measurements.

**Acceptance example** — A novice revisits an earlier definition. The first response stays frozen and the report distinguishes rereading from a first exposure.

### v0.7.6 · Reader Intelligence & Comprehension

- Evaluate unaided recall, misconceptions, credibility and application to a new task. Withhold answer keys until responses are frozen.
- Compare matched revisions with passage-level evidence, disagreement and missing coverage. Separate simulated outcomes from human comprehension, reading time and demand.

**Acceptance example** — A reader repeats a claim but misapplies it. The report distinguishes recall from transfer and points to the passage to retest.

### v0.8.0 · Persona Swarm Manager and research validation

The two tracks can proceed independently. Manager v0.8.0 bundles the v0.7.2 skill while v0.7.x development continues. Keep the skill version, Manager build, runtime and study baseline distinct. A passing installer check provides no evidence of product impact.

#### A · Installation and portability

| Step | Deliverable | Evidence required |
| --- | --- | --- |
| A1 | Select an explicitly trusted interpreter, a chosen project environment, the account's Manager runtime or a compatible existing Python. | Doctor identifies the active paths. A project-supplied Manager record cannot select an executable. |
| A2 | Bundle pinned standalone CPython and wheels with the same self-contained skill. | Offline doctor, initialization and preview in English and Thai, with Python and Node absent from PATH. |
| A3 | Provide a Thai and English desktop interface with a review step and diagnostics. | First-time users can complete setup without typing terminal commands and identify what will change. |
| A4 | Install once per account for selected agents. Preserve npx, manual copies and user-managed environments. | Two projects work without reinstalling. Conflicts stop before replacement. System Python, PATH and project history are preserved. |
| A5 | Build and verify macOS 13.3+ Apple Silicon and Intel DMGs, Windows x64 NSIS and Linux x64 AppImage and deb. | Native build, clean-machine checks, matching offline scorecards, license review, checksums and platform trust checks for each advertised download. |
| A6 | Reinstall, restore the previous copy and remove selected installations. | Exercise interrupted updates, persistent warnings, reviewed external Python restores, shared runtimes, modified files and resumable cleanup in disposable accounts. Verify the old and new installation paths independently. |

The [Manager development guide](installer/README.md) covers the desktop builds. Apply the [Manager evaluation plan](docs/manager-evaluation.md) per target. Keep the existing installation channels usable throughout. Approve public distribution separately after testing. Signing, macOS notarization and clean-device validation remain open for the unsigned release.

#### B · Human validation and recommendation outcomes

- Build a consented, de-identified benchmark from observations of people using real products. Reserve a held-out set for final evaluation. Include consented user recordings and count each participant once, regardless of the number of AI reviewers.
- Define issue matching, critical severity and disagreement resolution before scoring. Have reviewers assess findings blind to their source.
- Measure false positives, missed issues, calibration, repeatability and variation across models. Publish denominators, uncertainty and results by product category.

**Acceptance example** — For each benchmark task, show which simulated findings human reviewers confirmed, which lacked support and which critical problems the swarm missed.

### v0.9.0 · Release candidate

- Freeze the public commands, APIs and schemas. Document compatibility, migrations and recovery for earlier runs.
- Complete security, privacy, performance and token-cost reviews. Test native execution across providers and operating systems.
- Audit documentation, collect public beta feedback and resolve release blockers.

**Acceptance example** — Rehearse an upgrade on saved fixtures, verify that older reports remain readable and prevent misleading comparisons across incompatible protocols.

## v1.0.0 readiness criteria

These are proposed targets. Review the research thresholds during pilot studies, then freeze them before evaluating the held-out set. Record changes and their rationale. Publish the evidence for each criterion in the [acceptance record](docs/acceptance.md).

| Area | Proposed release criterion |
| --- | --- |
| Automated checks | 100% of required tests pass on macOS, Windows and Linux. |
| Reliability | Zero open critical bugs. At least 99% of scheduled native persona assignments return valid results across repeated runs. Report retries, failures and skips. |
| Scale | Verify 1–100 personas, including both boundaries and recovery from interrupted batches. |
| Provider coverage | Demonstrate live native execution on at least three AI providers. Record installation checks separately. |
| Human validation | Include at least 100 human participants across at least 10 real products and five product categories. |
| UX issue precision | At least 80% of distinct reported UX issues match confirmed issues on the held-out set. |
| Critical issue recall | Detect at least 90% of confirmed critical issues on the held-out set. Report an empty denominator as unverified. |
| Reproducibility | Mean absolute difference in overall scores across repeated matched runs is at most 0.5 points out of 10. Keep evidence, cohort, model, rubric and settings fixed. |
| Security | No unresolved high or critical vulnerabilities. |
| Documentation and compatibility | Document every command and mode, publish a compatibility policy and verify migration instructions. |

A stable release should explain what the evaluation can support, what remains uncertain and when to test with real people. Simulated choices alone cannot establish demand or predict conversion.
