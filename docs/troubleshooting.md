# Troubleshooting

Start in the product root. Replace the example directory with the one printed by your installer. Run the following command using your chosen Python interpreter.

```sh
python .agents/skills/persona-swarm/scripts/doctor.py --project .
```

| Symptom | What to check |
|---|---|
| The video command is missing | Verify the installed version. Upgrade to v0.7.1 or later for `video` and `doctor --video`. |
| A clip has no usable route | Verify FFprobe and FFmpeg, check the worker host separately, and supply a reviewed timed transcript if needed. An explicit level fails when unavailable. See the [video protocol](../skills/persona-swarm/references/video.md). |
| A video citation is rejected | Match a listed frame or transcript locator exactly. Check track boundaries for audio or native observations. Use the exact set of cited channels in `video_used`. |
| Skill missing | Check the [client directory](compatibility.md), the scope and the presence of `persona-swarm/SKILL.md`. Enable the skill and open a fresh session. Check for duplicate global copies. |
| Cannot create links | Use the Skills CLI with `--copy` or use the [manual installation](installation.md). Keep the entire skill directory together. |
| `python` unavailable | Use `python3.11` on Unix or `py -3.11` on Windows. Install venv and pip support for that interpreter. |
| Dependency missing or wrong version | Compare the doctor's `python` path with the activated environment. Run setup once or install the included requirements in a trusted environment. |
| Existing virtual environment preserved | Use its interpreter if trusted. For a failed setup, inspect the directory and move only the incomplete environment aside. Retry setup. Keep the run history intact. |
| PowerShell blocks activation | Call `.\.persona-swarm\.venv\Scripts\python.exe` directly. There is no need to change execution policy. |
| `needs_init` or `needs_product` | Run init or fill in the sanitized product brief. A missing brand promise leaves brand alignment unscored. |
| Runtime ambiguous | Provide the client ID from the compatibility table with `--runtime`. This selects a label only. |
| Native status unknown | Ask the host to inspect available subagent tools and free slots. An active terminal alone has no visibility into delegated tools. |
| Worker unavailable | Record an unstarted launch with `fail --not-started`. For a worker that started, preserve its failure reason. Allow one safe retry. |
| No new work appears | Inspect checkpoint for active slots, pause state and remaining budget. Never raise a user-set limit without authorization. |
| Resume reports changed evidence | Restore the original evidence or start a new run. Preserve the old snapshots for comparison. |

Consult [the operator protocol](../skills/persona-swarm/references/orchestration.md) for return transport, retries and review. Never include personal data, full transcripts or secrets when reporting a problem.
