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
| macOS 13.3+ Apple Silicon | DMG | Open the app from Applications after ejecting the volume. Check quarantine and signing. |
| macOS 13.3+ Intel | DMG | Repeat on Intel hardware, including an account with spaces in its home path. |
| Windows x64 | NSIS EXE | Standard account, WebView2 installed or missing, long paths and files held open. |
| Linux x64 | AppImage and deb | Test both formats separately, including missing desktop libraries and FUSE. Record OS package permissions. |

For each format, run a clean install in Thai and English. Include Thai characters and spaces in paths, an existing project, a fresh project and a conflicting manual skill. Check Codex, Claude Code and Cursor separately where available. Record unavailable host/OS combinations as **unverified**. A successful build or a local configuration file cannot establish agent support.

### Retest Manager v0.8.0

For both Mac DMGs, check `LSMinimumSystemVersion` is 13.3 and every checked Mach-O deployment target is at most 13.3. Test WebKit, installation and recovery on a clean 13.3 system before claiming minimum-version compatibility. Record WebView2 availability on Windows and GTK 3, WebKitGTK 4.1 and any FUSE requirement on Linux.

Repeat the dev.5 regression checks through the packaged v0.8.0 app in both languages. Record the observed result separately for each target. Retain the earlier language, agent selection, dependency and installation checks.

| Scenario | Pass condition |
| --- | --- |
| Bytecode and local edits | Copy the guide’s terminal commands in both languages. Check that managed files remain unchanged and Diagnostics, reinstall and removal work. Repeat with a recognized legacy cache in the skill or runtime. Verify that cache data is preserved separately. An unrelated file, invalid cache, source edit or link must remain protected. |
| Forwarding launcher | Install with a trusted external interpreter, then try a wrapper reporting a different `sys.executable`. Refuse the replacement. The original installation still passes Diagnostics. Repeat with a genuine independent venv. |
| Incomplete cleanup | Make the installed scripts read-only or hold a Windows file open. Require a warning with paths and preserved records. Release the lock, retry and verify no leftovers. Repeat with edited and added files, interrupted cleanup and a full test volume. Preserve unrecognized content. |
| Backup review | Use external Python, reinstall with bundled Python and move the original interpreter. Require a disabled restore with the previous path. Restore the path, review each agent’s version and interpreter and require explicit trust before executing external Python. Reject a stale review. |
| Persistent warning | With recovery blocked, switch tabs and languages. The warning, path and retry action must survive navigation and a failed retry. Clear only on a successful retry. |
| Shared interpreter | Install one agent with Bundled Python. For another agent try Existing Python via a path or link back to that runtime. Repeat with a venv created from the bundle using a copied launcher. Manager must refuse both and accept an independent compatible venv. Select Bundled Python explicitly, then remove one agent at a time in either order. The remaining installation must still pass Diagnostics. Include an older aliased setup and verify that its interpreter survives while needed. |
| Interpreter path | Choose an absolute path containing a `..` segment. Confirm rejection before any installation change. Retry with a valid external venv launcher. Confirm the selected launcher is retained. In a fresh session check the installed skill, interpreter and `manager.state` of `active`. |
| Interrupted operation | In a disposable snapshot, interrupt installation, update, restore and removal at each move and inventory write. Reopen and check the resulting skill, runtime, backups, inventory and project bytes. Verify recovery is repeatable. Include an interrupted undo after a failed same-version reinstall, and edits before a move, before commit and before cleanup. With an unexpected destination or changed files, require safe refusal and preserved data. Distinguish simulated disk states from process termination or power loss. |
| Immediate quit | Switch from EN to TH and quit immediately without adding a wait. On macOS use Command-Q. Confirm the process exits, then reopen the same build with the same account. TH must be active. Repeat from TH to EN. Record the requested and restored languages for each attempt. |
| Rapid changes | Select TH → EN → TH quickly and quit immediately. Repeat with EN → TH → EN. Reopen after each sequence. The final selection must match both the interface and `language.json`. Check that project settings, report language and installation inventory stay unchanged. |
| Earlier builds | With no native preference, open a profile with a valid dev.2 webview language. It should carry over. Choose the other language and relaunch. The saved native choice must take precedence over stale webview data. |
| Save failure | Make the language preference unwritable in a disposable profile. The selected language works for this session and the warning explains the limitation. Restore write access and verify that a new selection survives relaunch. |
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
| 10. Real host | Use the [Manager-only setup below](#manager-only-host-check), then follow the worker and report checks in the [native smoke test](../CONTRIBUTING.md#native-smoke-test). Record discovery, isolation, actual worker count, completion and evidence. Never pass old answers to workers. A fixture or simulated IPC response cannot pass this check. |

Record each attempt as pass, fail, blocked or unverified, with the step, reason and reproducible evidence. Require all applicable checks for a claimed target, zero unauthorized changes and zero parity differences. Review licenses, integrity, signing, macOS notarization and clean-device launch before public distribution. For v0.8.0, record the missing signatures and notarization as open issues. Keep untested devices marked unverified. Do not infer success on one architecture from another.

### Manager-only host check

Install the skill once through Manager in a disposable account. For [Pocket Pages](../examples/mobile-app), copy only `A.md` and `B.md` into a fresh project root and `config.yaml`, `product.md` and `brand.md` into its ignored `.persona-swarm/` folder. Skip the demo’s `install.py --example` command because it adds a second, project-local skill. Keep operator notes and prior results away from workers.

Start a fresh host session with no interpreter override. Verify that doctor identifies the expected account skill directory, selected Python and `manager.state` of `active`. Stop if the paths disagree. Run the two versions with three independent reviewers each (Buyer, Customer and Brand), using fresh contexts and matched profiles for B. Validate both results and compare reports. Record discovery separately from actual worker launches.

## Usability pilot

Recruit consenting AI-agent users who do not normally manage Python. Assign first-time participants to one route, balancing OS and language. Give the same task and access to the corresponding guide. Ask them to install, explain what changed, open two projects and remove the managed copy if applicable. Observe without coaching. Log help separately. Count participants once per first-use outcome.

Report unassisted successes / assigned participants, failed or abandoned attempts, manual commands, prompts, median time among completions, time to failure, repeat installs and recovery success. Compare Manager with npx using percentage-point differences and show counts by OS and language. Set numerical usability targets and sample size before a confirmatory test. A small pilot identifies friction. It cannot establish a population improvement. No telemetry is required.

## Keep Shor10 outcomes independent

The [v0.7.2 baseline](case-studies/shor10/baseline.md) and [recommendation history](case-studies/shor10/findings.md) continue independently. If authorized, replay a private frozen **fixture** through both runtimes and report only the match status. A packaging-only change needs deterministic parity checks. For a changed product, run a matched retest with the original profiles and task in fresh contexts, without prior results. Record that retest alongside the implemented change and the separately measured human outcome. Use the [study validation plan](case-studies/shor10/validation.md) for impact. Keep Shor10 out of the held-out benchmark.
