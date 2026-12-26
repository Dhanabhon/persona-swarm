# Troubleshooting

Open the product root in Codex and send `$persona-swarm doctor`. Check the `skill` and `python` paths first. For a terminal check, use your chosen interpreter. This example assumes a global Codex install. For project-only installation, replace `$HOME/.agents` with `.agents`.

```sh
python -BEs -X utf8 "$HOME/.agents/skills/persona-swarm/scripts/doctor.py" --project .
```

| Symptom | What to check |
|---|---|
| The video command is missing | Verify the installed version. Upgrade to v0.7.1 or later for `video` and `doctor --video`. |
| A clip has no usable route | Verify FFprobe and FFmpeg, check the worker host separately, and supply a reviewed timed transcript if needed. An explicit level fails when unavailable. See the [video protocol](../skills/persona-swarm/references/video.md). |
| A video citation is rejected | Match a listed frame or transcript locator exactly. Check track boundaries for audio or native observations. Use the exact set of cited channels in `video_used`. |
| Skill missing | Check the [client directory](compatibility.md), the scope and the presence of `persona-swarm/SKILL.md`. Enable the skill and open a fresh session. Check for duplicate global copies. |
| Cannot create links | Use the Skills CLI with `--copy` or use the [manual installation](installation.md). Keep the entire skill directory together. |
| `python` unavailable | Try a trusted `python3.11` on Unix or `py -3.11` on Windows. Ask your agent to explain downloads and get permission before making changes. |
| Dependency missing or wrong version | Compare the doctor's `python` path with your chosen environment. Reuse a compatible interpreter or follow [manual setup](installation.md#2-prepare-the-python-environment) with pip and venv. |
| Existing virtual environment preserved | Use its interpreter if trusted. For a failed setup, inspect the directory and move only the incomplete environment aside. Retry setup. Keep the run history intact. |
| PowerShell blocks activation | Call `.\.persona-swarm\.venv\Scripts\python.exe` directly. There is no need to change execution policy. |
| `needs_init` or `needs_product` | Run init or fill in the sanitized product brief. A missing brand promise leaves brand alignment unscored. |
| Runtime ambiguous | Provide the client ID from the compatibility table with `--runtime`. This selects a label only. |
| Native status unknown | Ask the host to inspect available subagent tools and free slots. An active terminal alone has no visibility into delegated tools. |
| Worker unavailable | Record an unstarted launch with `fail --not-started`. For a worker that started, preserve its failure reason. Allow one safe retry. |
| No new work appears | Inspect checkpoint for active slots, pause state and remaining budget. Never raise a user-set limit without authorization. |
| Resume reports changed evidence | Restore the original evidence or start a new run. Preserve the old snapshots for comparison. |

## Optional Manager

The [desktop installer](installation.md#optional-persona-swarm-manager) is optional. The v0.8.0 installers are unsigned and the Mac app has no Apple notarization. If your system blocks installation, keep its protections enabled and use the [global Skills CLI](installation.md#skills-cli) where permitted.

| Symptom | What to check |
|---|---|
| Existing copy or link | In a fresh Codex session, send `$persona-swarm doctor`. Keep a working setup. To [switch to Manager](installation.md#optional-persona-swarm-manager), back up first and use the original installation method. Leave shared link targets intact. |
| Modified copy or Python caches | Use `-BEs -X utf8` for manual calls. Recognized caches can be set aside under `PersonaSwarm/bytecode-backups`. If Manager still reports modifications, back up your edits. Compare the copy with the trusted original before restoring any files. Select **Refresh** afterward. Keep unknown files and links intact. |
| Cleanup paused | Keep `pending.json`. Close apps using the listed files, check permissions and select **Try again**. The change can be saved even if cleanup could not finish. Preserve added or changed files. Never discard older staging folders solely by name. |
| Restore unavailable | Check the backup version and Python path for each agent. Put the original trusted interpreter back in place and refresh. Confirm only paths you trust. A changed selection requires review again. |
| Interrupted update | Reopen Manager and let it check for incomplete moves. Run **Diagnostics** on the restored installation. If recovery stops, preserve affected skill directories and the [entire Manager data folder](../installer/README.md), including `pending.json`, `inventory.json`, `install-*` and `previous`. Keep the error message for review. Use verified backups for manual recovery and avoid resetting the inventory or forcing a reinstall. |
| Python path refused or `manager.state` is `invalid` | Use the full path without `..`. Select the executable in your own virtual environment directly, avoiding shims that forward to a different interpreter, or choose **Bundled Python** for a runtime shared by Manager. A link to Manager’s interpreter or a virtual environment created from it still depends on that runtime. Verify `skill`, `python` and `manager.state` in a fresh session before removing any copy that shares Python. |
| Existing Python fails validation | Use a trusted absolute path to Python 3.11+ without quotes or flags. Check the list of missing packages in your selected language. Retry with **Bundled Python** or prepare the [required versions](../skills/persona-swarm/requirements.txt) separately in your own environment. |
| Diagnostics lists no skills | Diagnostics covers only unmodified installations managed by this app. Use the agent's doctor command for an existing npx or manual installation. |
| Diagnostics passes but the agent fails | Open a fresh agent session. Compare doctor paths with the selected installation. A project copy or explicit interpreter may take precedence. Only trust `manager-runtime.json` from a known Manager installation under your account. |
| No agent selected | Choose each target yourself. Local configuration files provide hints. A missing hint does not block selection. Verify the agent and worker tools in a live session. |
| Need to undo an installation | Review **Manage skills**. Restore requires a previous backup. Remove applies to unmodified managed installations and their backups. Preserve the project's `.persona-swarm/` directory. |

Consult [the operator protocol](../skills/persona-swarm/references/orchestration.md) for return transport, retries and review. Never include personal data, full transcripts or secrets when reporting a problem.
