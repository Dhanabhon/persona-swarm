# Changelog

## 0.8.0 · Persona Swarm Manager

[Download Manager v0.8.0](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.8.0) for Apple Silicon or Intel Mac, Windows x64 or Linux x64. The release includes five installers and `SHA256SUMS`. The installers are unsigned and the Mac app is unnotarized. The bundled evaluation engine remains at [v0.7.2](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.7.2).

- Install once per account for Codex, Claude Code or Cursor. Use the bundled Python or select a trusted interpreter. Review changes, run diagnostics, restore a previous copy or remove the selected installations. Existing npx and manual installation methods remain available.
- Add a bilingual Manager chapter and separate installation checks from study outcomes in the [evaluation plan](docs/manager-evaluation.md).

### Changes during development

- Manager 0.8.0-dev.5 checks the running Python before replacement, shows backup versions and interpreter paths, and asks for trust before restoring an external Python. Interrupted cleanup can resume and warnings stay visible across tabs. Both Mac builds declare macOS 13.3. The bilingual guide and package checks cover the new behavior.
- Reuse dependency caches and the compiled frontend in Manager preview builds. Run duplicate Intel host checks once while keeping separate ARM checks and native verification inputs.
- Manager 0.8.0-dev.4 protects managed copies from Python cache issues, rejects ambiguous interpreter paths and links into its private runtime, and checks for interrupted updates on restart. The Thai and English guides cover safe commands and recovery.
- Manager 0.8.0-dev.3 saves the selected interface language when you choose TH or EN so it survives an immediate quit. A warning explains when the choice can only be used for the current session.
- Manager 0.8.0-dev.2 requires explicit agent selection, ignores empty agent folders, and explains how to keep or migrate an existing installation. Python dependency errors now show the required versions and a reviewed switch to bundled Python in Thai and English.

## 0.7.2

- Add opt-in natural and forced progressive disclosure for reviewed video bundles and UTF-8 Markdown or plain text. Keep ordinary evaluations unchanged.
- Freeze checkpoint decisions per attempt before advancing. Recover a current checkpoint with `reveal`. Reject stale decisions, early returns and undisclosed citations.
- Report eligibility, missing decisions, interest, comprehension and reasons in English and Thai. Preserve replay without source files and withhold deltas when exposure differs.
- Plan document ingestion, reader behavior and comprehension milestones for v0.7.4–v0.7.6.

## 0.7.1

- Prepare consented, redacted local video evidence with optional tool diagnostics, timed SRT or WebVTT, sampled PNGs, extracted audio or a host-readable clip.
- Freeze asset hashes and timestamps. Check each worker's channels and citations. Keep media out of exports and distinguish shared observations from personal actions.
- Show channel coverage and evidence timelines in English and Thai. Withhold matched deltas if the prepared or cited channels change. Existing evaluations remain opt-in and quick remains the default.

## 0.7.0

- Use frozen aliases in adaptive decisions. Show a separate recount with later mappings while retaining the original wave history.
- Preserve raw business positions, separate ambiguous subjects and normalize explicitly reversed propositions.
- Add offline `review-draft`, verbatim worker excerpts and source-bound review decisions. Show unresolved citations in English and Thai reports and withhold disputed scores, findings, checks and signals from synthesis.
- Add optional business evidence for offer comprehension, usability, perceived value, intent, willingness to pay and separately attested transaction samples. Show task success, pre-submit stages, opposing evidence and measurable research priorities.
- Preview current token estimates and assignments in every evaluation mode. Apply configurable thresholds, one-time approval and budget checks to persona and reviewer work. Report measured usage separately from estimates and unknowns.
- Add opt-in adaptive waves with a frozen diverse roster, coverage requirements, minority signals, checkpoint recovery and explicit stop reasons. Lock matched cohorts and withhold unsupported score deltas.
- Keep existing finalized reports readable. Finish open runs with their original version. Adversarial runs now reserve and record all five reviewers individually before finalization.

### Journey visualization from the v0.6.3 milestone

- Add an opt-in private journey dashboard with a task funnel, ordered replay, click heatmaps and keyboard-accessible text alternatives.
- Check reviewed local PNGs against the evaluation, evidence IDs and viewport. Separate repeated clicks, distinct personas, missing frames, measured usage and unknown costs.
- Group thousands in English and Thai dashboards without changing saved scores, IDs or JSON.

## 0.6.2

- Let each worker choose a route to a shared goal with explicit autonomous mode.
- Bind a prediction and fresh isolated surface to each attempt. Gate retries on cleanup and provide an optional offline Chromium adapter.
- Compare ordered controls and separate voluntary exits, safety stops, limits and observed completion in English and Thai reports.

## 0.6.1

- Add opt-in screen control through host tools, per-attempt capability checks, device assignment and a strict direct-only option.
- Report actual execution coverage separately from host capabilities. Withhold matched deltas when the tools or fallback routes change.
- Schedule slow offline tests early with four pytest workers. Keep the complete operating system matrix and both Ruff checks.

## 0.6.0

- Collect optional mobile and desktop journey records with ordered evidence, stops, observed friction, confidence and recovery. Keep predictions and explanation outcomes separate.
- Show per-device coverage, observed clicks, measured durations, contrasting outcomes and minority views in English and Thai.
- Require separate authorization for direct browser work. Validate redacted PNG references and preserve historical reports.
- Suggest quick on explicit Codex invocation and disable implicit invocation.

## 0.5.0

- Added six profile attributes, optional segments and explicit sources for research inputs and population weights.
- Flag similar profiles before dispatch and repeated reasoning after collection. Preserve all votes and surface minority decisions.
- Compare contributor counts, raw values, weighted values and segment contributions in English and Thai. The original scorecard and verdict stay unchanged.
- Segmented customer concept-validation tasks require an explicit choice. Experiment tasks retain their existing measures. Legacy reports remain readable.

## 0.4.0

- Added English and Thai scenario checks before dispatch, with sanitized originals and suggested changes.
- Added matched experiments and offline sensitivity reports for one or more factors. Separate offer, visible option, verified behavior and simulated choice.

## 0.3.0

- Added standard, strict and adversarial anti-bias review levels across evaluation routes. Strict reviews capture counterevidence, alternatives and decision conditions for each task.
- Added an independent five-role review for adversarial runs. These assessments stay separate from persona outcomes and scores.
- Added integrity diagnostics to the English and Thai reports, with guidance on interpreting score concentration, evidence coverage and disagreements.
- Retest inherits the baseline review level. Create a fresh baseline for a different level or a run from before v0.3.0. Preserve earlier runs for offline reporting.

## 0.2.0

- Added seven-axis score radars and matched Before/After overlays to offline dashboards and Markdown exports, including standalone comparisons.
- Embedded Google Sans for Latin and Thai text with its license. Replaced system pickers and disclosure markers with styled keyboard-accessible controls.
- Preserved offline reporting from 0.1.0 snapshots. Missing or unmatched dimensions stay unplotted.

## 0.1.0

- Added an English skill with six evaluation sizes, ten role guides, nine scenarios and six product presets.
- Added Skills CLI and manual installation guides for ten targets, project-local Python setup, runtime detection and a doctor command that separates host capability from package health.
- Added UTF-8 worker delivery for PowerShell and POSIX shells, plus offline validation for Linux, macOS and Windows.
- Added capacity-aware scheduling for up to 100 personas, diversity checks, a reviewed batch inbox, optional token limits and durable pause, checkpoint and resume commands.
- Added evidence-based majority and minority outcomes, opposing checks and per-batch saturation trends to the reports and dashboard.
- Added evidence-linked worker validation, bounded retries, persona revisions, run history, weighted scoring, scoped verdicts and regression comparisons.
- Added English and Thai Markdown reports, JSON exports, a standalone dashboard and four synthetic product examples.
- Added isolated installation checks, offline pipeline tests and a separate native evaluation procedure.
