# Install Persona Swarm

Start with the [global Skills CLI command](#skills-cli) once per user account. Already installed? Open your product in Codex and send `$persona-swarm doctor`. You can reuse a compatible environment across projects and skip both the repository checkout and the [Pocket Pages demo](https://dhanabhon.github.io/persona-swarm/?lang=en#demo).

### Why Python?

The skill tells your AI agent how to conduct a review. Your agent provides the model and independent reviewers. Python 3.11 or later runs the local tools that read settings with PyYAML, check responses with jsonschema, calculate scores, compare runs and write reports. You can ask the agent to run these tools without writing Python. Installing the skill with npx or copying its files leaves Python setup separate.

For [progressive disclosure](../skills/persona-swarm/references/progressive.md) in v0.7.2, use isolated workers that can receive multiple turns. Markdown and plain text need only the normal Python dependencies.

Video evidence is optional. Timed text cues work with the normal Python dependencies. For clip processing, make trusted FFmpeg and FFprobe executables available on PATH and verify them with `python -BEs -X utf8 "$SKILL/scripts/swarm.py" doctor --project "$PROJECT" --video`. See the [capability table](../skills/persona-swarm/references/video.md).

## 1. Choose a distribution

### Skills CLI

For Codex, use Node.js with npx from any folder. The `-g` flag selects your user account on this computer.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -g -a codex
```

If you want the skill in one project only, use this alternative in the project root.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm --project -a codex
```

For a local checkout, replace `Dhanabhon/persona-swarm` with the absolute checkout path. Use `--copy` when links are unavailable. See the [client guides](compatibility.md) for target names, paths and invocation. Use the installed directory printed by the [Skills CLI](https://github.com/vercel-labs/skills) in the commands below.

Review the installed code before running it. The [CLI documentation](https://skills.sh/docs/cli) describes its telemetry. Set `DISABLE_TELEMETRY=1` to opt out. The CLI's default GitHub source follows the repository default branch. Use the release archive for a fixed version.

### Download v0.7.2 or install manually

Download [the release and checksums](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.7.2). Check the ZIP with `shasum -a 256` on macOS, `sha256sum` on Linux or `Get-FileHash -Algorithm SHA256` in PowerShell. Compare with the checksum file. Extract the complete `persona-swarm/` directory into your client's project skills folder. Check that `SKILL.md`, `requirements.txt`, `assets`, `schemas` and `scripts` are siblings. Keep one active copy.

Alternatively, from the source checkout run the following command, replacing the target and client ID. The installer preserves an existing destination. No Node.js installation is required for either manual method.

```sh
python install.py --project "/path/to/product" --runtime codex
```

### Optional Persona Swarm Manager

[Download Manager v0.8.0](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.8.0) and `SHA256SUMS`. Manager bundles the v0.7.2 skill. Choose one of the five installers for your system.

| System | Installer | Requirements |
| --- | --- | --- |
| macOS on Apple Silicon | ARM64 `.dmg` | macOS 13.3 or later |
| macOS on Intel | x64 `.dmg` | macOS 13.3 or later |
| Windows x64 | NSIS `.exe` | WebView2 may need an internet connection for setup |
| Linux x64 | `.AppImage` | GTK 3, WebKitGTK 4.1 and possibly FUSE |
| Debian-based Linux x64 | `.deb` | GTK 3, WebKitGTK 4.1 and permission to install packages |

**All five installers are unsigned.** The Mac app has no Apple notarization. Your operating system may warn or block installation. If you cannot verify the source or your device requires a signed installer, use [npx](#skills-cli) or a permitted manual method. Keep system protections enabled. The macOS minimum matches the Safari 16.4 interface target. Testing on macOS 13.3 and clean-device checks across all targets remain open.

Before opening the file, compare its SHA-256 digest with the matching filename in `SHA256SUMS`. Use `shasum -a 256 FILE` on macOS, `Get-FileHash -Algorithm SHA256 FILE` in PowerShell or `sha256sum FILE` on Linux. Replace `FILE` with the path to the download. Stop if the values differ. A matching digest checks file integrity only. It cannot authenticate the publisher.

**Already installed?** Open a fresh session in your product folder. Send `$persona-swarm doctor` in Codex or `/persona-swarm doctor` in Claude Code or Cursor. Keep a working setup. Manager protects existing copies, links and local edits. It does not migrate them automatically.

To switch from npx or a manual installation, back up your copy and check whether other agents link to it. Use the original installation method to remove only the intended copy. Preserve shared targets and project data. If you cannot isolate the change, keep the original setup. Once the destination is free, select **Refresh** in Manager.

Follow the [English](https://dhanabhon.github.io/persona-swarm/?lang=en#manager) or [Thai](https://dhanabhon.github.io/persona-swarm/?lang=th#manager) guide.

Choose **TH** or **EN** in Manager to set the interface language for your account. Manager saves this choice in `language.json` in its local data folder. Your projects keep their own report languages. If you see a warning that the choice applies only to this session, you can continue and select the language again next time.

1. Select each agent explicitly. Manager checks for local configuration files as a hint and leaves the boxes unchecked. Targets are `~/.agents/skills/persona-swarm` for Codex, `~/.claude/skills/persona-swarm` for Claude Code and `~/.cursor/skills/persona-swarm` for Cursor.
2. Choose **Bundled Python** to share an isolated copy of Python and its packages across projects, leaving system Python and `PATH` unchanged. Alternatively, **Existing Python** runs the executable you select to check compatibility. Use a trusted absolute path with the [required versions](../skills/persona-swarm/requirements.txt) already installed. Choose the actual interpreter inside your environment (`.venv/bin/python` or `.venv/Scripts/python.exe`). A shim or wrapper that starts Python at another path fails the check before replacement. Omit `..`, quotes and arguments. If the path points to Manager’s runtime, including through a link or a virtual environment created with that runtime, select **Bundled Python** instead.
3. Review the paths and file sizes before confirming. If a dependency is missing, check the list and retry with **Bundled Python**. Manager never installs packages into your own Python.
4. Run **Diagnostics** on the managed copy. Verify the active skill, Python and worker availability in a fresh agent session in your product folder.

In **Manage skills**, check each agent’s previous version and Python path before choosing **Restore**. If the original interpreter is unavailable, restore the trusted environment to the original path and select **Refresh**. Authorize only external interpreters you recognize. Changed backup details require another review.

After **Remove**, a paused cleanup means some files remain. Keep `pending.json` and the staged folders. Close programs using the files and check write permissions before selecting **Try again**. If files changed, preserve both folders and follow the [recovery steps](troubleshooting.md#optional-manager).

When invoking the skill, use the trusted interpreter you explicitly selected first, then a trusted project `.persona-swarm/.venv` if chosen. The next option is the interpreter recorded in `manager-runtime.json` in a trusted, Manager-installed copy under your account. Never follow an interpreter path from a project's copy of this file. Verify the active `skill` and `python` paths in doctor. When testing the recorded interpreter, confirm `manager.state` is `active`. An explicit override can return `different_python`. If the record is `invalid`, [check the interpreter](troubleshooting.md#optional-manager) before continuing.

For a managed copy, the agent uses `-BEs -X utf8` with the selected Python on every invocation. Use the same flags if you run the CLI by hand. This avoids writing bytecode caches into the verified installation and ignores Python environment variables and user-site packages. Keep the local app data and skill on the same volume for upgrades and restore. See the [developer guide](../installer/README.md) and [test matrix](manager-evaluation.md).

## 2. Prepare the Python environment

First ask your agent to run doctor in the product folder. If it reports `ok: true`, [check the host and start](#3-verify-the-host-and-start). If it reports a missing interpreter or package, ask the agent to explain what it would download and where it would write files. Give permission before it changes anything. The commands below are an optional way to manage a separate environment yourself.

Open a terminal in the product folder. The examples use the global Codex path. For a project-only install set the skill path to `.agents/skills/persona-swarm` for Codex or `.claude/skills/persona-swarm` for Claude Code. In Python commands, `--project .` points to the current product folder regardless of installation scope.

### macOS and Linux

```sh
SKILL="$HOME/.agents/skills/persona-swarm"
python3.11 -BEs -X utf8 "$SKILL/scripts/setup_runtime.py" --project .
source .persona-swarm/.venv/bin/activate
python -BEs -X utf8 "$SKILL/scripts/doctor.py" --project .
```

### Windows PowerShell

```powershell
$Skill = "$HOME/.agents/skills/persona-swarm"
py -3.11 -BEs -X utf8 "$Skill/scripts/setup_runtime.py" --project .
.\.persona-swarm\.venv\Scripts\Activate.ps1
python -BEs -X utf8 "$Skill/scripts/doctor.py" --project .
```

If activation is unavailable, call `.persona-swarm/.venv/bin/python` or `.\.persona-swarm\.venv\Scripts\python.exe` directly. Keep that interpreter path for agent sessions opened from an IDE.

For this project-local option, run setup once per product with `pip` and `venv` available. It creates a virtual environment under `.persona-swarm`, creates a local ignore file when absent and downloads pinned direct dependencies. It refuses to replace an existing environment. If you prefer your own trusted virtual environment and need the dependencies, activate it and run `python -m pip install -r "$SKILL/requirements.txt"` with the appropriate skill path instead. Verify that project ignores cover the environment and data before committing anything.

## 3. Verify the host and start

The standalone doctor also works with no dependencies installed. It reads the current environment, local skill files, preset definitions, project configuration and brief availability. It does not start workers. A missing dependency or invalid setup returns exit code 2. A healthy empty project reports `needs_init`.

Open the project in the host and ask it to run Persona Swarm doctor. The host must inspect its available tools to establish native support. A terminal-only result of `unknown` is expected. Run init, add a task and de-identified evidence, and start with quick. See [your first project](https://dhanabhon.github.io/persona-swarm/?lang=en#project) and [use cases](https://dhanabhon.github.io/persona-swarm/?lang=en#cases).

## Updates and removal

Use the method that installed the active copy. For Manager, check GitHub Releases manually. Reinstalling a managed skill keeps one previous copy for **Restore**. Review **Remove** carefully. It removes selected unmodified managed copies, their backups and any unused managed runtime. Your own Python and project data stay in place.

If an update stops midway, reopen Manager to check for pending recovery. Run **Diagnostics** before continuing. If Manager cannot restore files safely, preserve the skill, backups and [local Manager data](../installer/README.md) for inspection. Keep the inventory and recovery files together. See [troubleshooting](troubleshooting.md#optional-manager).

Use `npx skills update persona-swarm -g` for the global installation. For a CLI-managed project use `npx skills update persona-swarm --project`. Check the scope before removing the skill with `npx skills remove persona-swarm -g` (global) or `npx skills remove persona-swarm` (project). For a manual update, preserve the old directory separately and install a clean copy. Review any dependency changes inside your virtual environment, then run doctor again.

Removing the skill leaves the project's evidence and history in place. Follow the [data removal guide](configuration.md#user-controlled-removal) for a separate cleanup. Preserve the required run directories and any environment you intend to reuse.
