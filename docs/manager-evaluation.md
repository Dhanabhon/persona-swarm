# v0.8.0 · Evaluating Persona Swarm Manager

[Roadmap](../ROADMAP.md) · [Build and test](../installer/README.md) · [Verification record](acceptance.md) · [Product research](case-studies/shor10/validation.md)

**Decision.** Can a person who already uses an AI agent set up Persona Swarm once, use it in two projects and remove it without changing their existing Python environments? Keep the existing installation methods available regardless of the result.

## Baseline and comparison

Freeze the skill revision, Manager build, runtime lock, installer SHA-256, OS build, CPU, host version and language for each trial. Record the actual baseline for each machine before opening the installer. Use disposable accounts and synthetic projects. Do not collect shell history, environment values, identifiers or customer content. Keep any private observation log in the study project's ignored `.persona-swarm/` folder. Publish only approved, de-identified aggregates.

Compare three routes with the **same skill revision** and equivalent tasks.

- Global npx with the existing environment and documented setup if needed. Also verify the ZIP and `install.py` paths as compatibility checks.
- Manager with the bundled Python in a fresh account without Python or Node.
- Manager with a trusted existing environment. Test a missing dependency separately. Never allow Manager to repair that environment with pip.

Use a clean snapshot per trial. Include both a ready machine and a machine missing Python and Node for the baseline. If prerequisites are missing, record the blocked step, assistance and elapsed time. Keep a failed attempt in the denominator. Record time spent acquiring prerequisites separately from the time in the installer.

## Native test matrix

| Target | Packages | Additional scenarios |
| --- | --- | --- |
| macOS Apple Silicon | DMG | Open the app from Applications after ejecting the volume. Check quarantine and signing. |
| macOS Intel | DMG | Repeat on Intel hardware, including an account with spaces in its home path. |
| Windows x64 | NSIS EXE | Standard account, WebView2 installed or missing, long paths and files held open. |
| Linux x64 | AppImage and deb | Test both formats separately, including missing desktop libraries and FUSE. Record OS package permissions. |

For each format, run a clean install in Thai and English. Include Thai characters and spaces in paths, an existing project, a fresh project and a conflicting manual skill. Check Codex, Claude Code and Cursor separately where available. Record unavailable host/OS combinations as **unverified**. A successful build or a local configuration file cannot establish agent support.

### Retest the 0.8.0-dev.2 preview

Repeat these checks through the packaged app in both languages. Record the observed result separately for each target.

| Scenario | Pass condition |
| --- | --- |
| Agent selection | Start with settings for one agent only. Install a skill for each of the other two, remove both, refresh and reopen. Empty skill folders never trigger detection. Only the configured agent has a hint. Installation starts with no targets selected. |
| Missing dependencies | Choose a trusted, empty Python environment. The app names missing packages and explains the next step in the selected language. The previous installation still passes Diagnostics. Retry with Bundled Python and verify the external environment remains unchanged. |
| Existing installation | Test a manual copy, a shared link and a modified managed copy. Each is protected. Check that guidance explains how to verify the existing setup in a fresh session. Exercise the optional switch on a disposable copy using the original installer. Confirm that shared targets and edits survive. |

## Protocol and release checks

| Check | Observation and pass condition |
| --- | --- |
| 1. First use | Time from opening the downloaded file to a passing `$persona-swarm doctor` in a fresh host session. For bundled setup, zero terminal commands typed by the user and zero user-installed Python, pip or Node prerequisites. Record OS prompts separately. |
| 2. Isolation | Compare system and user PATH, shell profile hashes, Python executables, global package inventories and existing venvs before and after install, update, restore and removal. No unexpected change. Inventory OS webview or package requirements separately. |
| 3. Offline use | With the OS webview ready, deny network access. Check installation of the packaged skill, diagnostics and a synthetic preview. Record network requests. A hosted AI session is a separate online test. |
| 4. Selection | Verify the chosen interpreter, trusted project venv and account record in order. Check the reported paths, broken or wrong-agent records, a malicious project record, failed dependencies and missing executables. No silent installs. |
| 5. Reuse | Initialize a second project in a fresh session. No additional installs or project venvs. Each project keeps its own ignored `.persona-swarm/` data. No run, brief or evidence crosses projects. |
| 6. Parity | Run `tools/verify_package.py --compare-modeled`. Compare both full scorecards exactly, including the matched retest, using identical synthetic responses. Verify Thai and English report rendering with the offline suite. Any mismatch blocks promotion. |
| 7. Safety | Cancel the confirmation, then test changed files, links, invalid checksums, read-only folders, low disk, concurrent operations and an interrupted write. Preserve unowned bytes. Test a clean retry or documented recovery after interruption. |
| 8. Lifecycle | Install one agent, add a second, update, check doctor, restore the previous copy and remove one agent at a time. Preserve shared runtimes until the last reference is gone. Preserve external interpreters, prior project data and unrelated skills. Test app removal separately. |
| 9. Legacy paths | Repeat the CLI and manual installation checks and an existing project evaluation with Manager absent. Existing installations require no migration. |
| 10. Real host | Follow the [native smoke test](../CONTRIBUTING.md#native-smoke-test) on a fictional product. Record discovery, isolation, actual worker count, completion and evidence. Never pass old answers to workers. A fixture or simulated IPC response cannot pass this check. |

Record each attempt as pass, fail, blocked or unverified, with the step, reason and reproducible evidence. Require all applicable checks for a claimed target, zero unauthorized changes and zero parity differences. Review licenses, integrity, signing, macOS notarization and clean-device launch before public distribution. Do not infer success on one architecture from another.

## Usability pilot

Recruit consenting AI-agent users who do not normally manage Python. Assign first-time participants to one route, balancing OS and language. Give the same task and access to the corresponding guide. Ask them to install, explain what changed, open two projects and remove the managed copy if applicable. Observe without coaching. Log help separately. Count participants once per first-use outcome.

Report unassisted successes / assigned participants, failed or abandoned attempts, manual commands, prompts, median time among completions, time to failure, repeat installs and recovery success. Compare Manager with npx using percentage-point differences and show counts by OS and language. Set numerical usability targets and sample size before a confirmatory test. A small pilot identifies friction. It cannot establish a population improvement. No telemetry is required.

## Keep Shor10 outcomes independent

The [v0.7.2 baseline](case-studies/shor10/baseline.md) and [recommendation history](case-studies/shor10/findings.md) continue independently. If authorized, replay a private frozen **fixture** through both runtimes and report only the match status. A packaging-only change needs deterministic parity checks. For a changed product, run a matched retest with the original profiles and task in fresh contexts, without prior results. Record that retest alongside the implemented change and the separately measured human outcome. Use the [study validation plan](case-studies/shor10/validation.md) for impact. Keep Shor10 out of the held-out benchmark.
