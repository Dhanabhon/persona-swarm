# Compatibility

For adversarial runs, check that the host can launch five additional isolated reviewers. They can run in batches after the persona assignments. A host with only one free slot can run them sequentially. Without independent workers, adversarial review is unavailable. See [acceptance records by release](acceptance.md).

## v0.8.0 optional Manager preview

The [desktop installer](installation.md#optional-persona-swarm-manager) targets user-level copies for Codex, Claude Code and Cursor. The [verification record](acceptance.md#v080-manager-development-preview) distinguishes package tests, Codex discovery and live evaluations. The earlier CLI results below apply to their original methods. The Manager preview does not change the ten-client CLI distribution or supply an AI host.

## v0.7.2 progressive disclosure

Requires independent, persistent multi-turn worker contexts and an operator who can restrict access to the current packet and authorized attachments. The CLI cannot sandbox a host with unrestricted file access. A plain UTF-8 document or timed transcript needs no media tools. Native windows require FFmpeg with MPEG-4 video and AAC for a source with audio. Verify the actual attachments on the chosen host. Unsupported channels remain unknown.

The [protocol](../skills/persona-swarm/references/progressive.md) is opt-in. Ordinary packets and finalized v0.7.1 and earlier reports require no migration. Finish older open runs with the original skill. Progressive and ordinary runs are different comparison protocols.

## v0.7.1 video evidence

No additional Python dependency is required. Run `doctor --video` on the machine that will prepare the evidence. Text-only hosts can use timed transcripts. Clip inspection uses local `ffprobe`. Extraction also needs `ffmpeg` with the input codec, the showinfo and scale filters and PPM output. Use a current trusted installation on PATH. Ordinary commands do not probe media tools. Reports from v0.7.0 and earlier can be regenerated without them.

A host's ability to start workers says nothing about its ability to display frames, play audio or read video. Check the exact worker interface with a fictional, non-sensitive sample. A tool that returns stills demonstrates frame access only. Record the [actual channels](../skills/persona-swarm/references/video.md) on every task. Keep unsupported claims unknown.

## v0.7.0

Older finalized reports remain readable without synthetic usage, waves or business judgments. Finish older open runs with their original version. Fixed modes retain their sizes. Every new evaluation has a pre-dispatch estimate, and adversarial reviews require individual reservations and returns. Use the same protocol for matched retests. See [operator migration notes](../README.md#operator-commands-and-migration). New v0.7.0 runs record `analysis_revision: 2`. Older finalized snapshots retain their grouping and scores. Use `review-draft` to preview the current review rules on stored responses without changing their exports. Use the original Skill to complete an older open run. The native demonstration covers the local host only.

## Reviewed journey dashboard in v0.7.0

Both review commands run offline with Python 3.11+ and the existing dependencies. A browser with JavaScript enabled displays the local HTML. The optional export accepts direct journeys from behavioral runs, including previous releases. Older reports without journeys remain readable. A host must supply consent, actual event positions, viewport frames and review. Omit unavailable evidence. See the [review procedure](../skills/persona-swarm/references/visualization.md).

## Autonomous journeys in v0.6.2

This mode requires independent workers and a host able to restrict, isolate and close each surface. A shared screen can support sequential attempts only after cleanup. The optional synchronous Playwright adapter accepts an existing browser and creates offline contexts. It never installs browser software. Other hosts can implement the same [session protocol](../skills/persona-swarm/references/autonomous.md) with their own controls. Hosts without per-worker direct access can run a separate evidence-only study.

## Screen control in v0.6.1

A client installation test establishes file compatibility only. Check the tools of the current worker on the assigned device. Some hosts expose screenshot and pointer tools only to the operator. Browser automation that chooses controls using a DOM is a separate channel. A local sandbox viewer can relay a frozen test surface when remote browsing is unavailable. Record the viewer, driver, emulation and network conditions in the method. A screenshot transcript alone never qualifies.

The skill does not provision remote desktops, install a model SDK or require an API key. For an existing provider integration, the host supplies the isolated surface, enforcement of permissions and a way to display the local check. See the [protocol](../skills/persona-swarm/references/orchestration.md#computer-use).

## Explicit invocation in Codex

The [Codex metadata](../skills/persona-swarm/agents/openai.yaml) sets `policy.allow_implicit_invocation` to `false` and suggests `$persona-swarm quick`. Use the skill name explicitly. Choose larger runs, adversarial review and behavioral tracking separately. The [Codex skill policy](https://developers.openai.com/codex/skills/) applies to Codex. Other clients may ignore this metadata or use their own discovery settings.

Verified on macOS with Codex CLI 0.179.0. A fresh app-server with isolated home directories discovered the project-local skill through `skills/list` and returned the quick prompt. Each probe used a new ephemeral thread and a loopback-only request collector. A generic request to evaluate a product using simulated personas omitted the skill from the outgoing skill list. Both `$persona-swarm` and `$persona-swarm quick` loaded its instructions, as did a structured skill selection with the suggested prompt. As a control, switching the policy to `true` in the disposable copy restored the skill listing for the generic prompt. These checks stopped before model inference and did not test model responses, worker launches or the desktop picker UI.

## Client installation results from v0.2.0

Use the linked guides for client-specific installation, invocation and limitations. In the table, **Pass** means the Skills CLI installed the full local package into an isolated project for that target ID. The test compared every distributed file with the source and ran doctor, init and generation of 100 distinct profile IDs. Manual installation paths also have automated coverage. The installer test does not launch the client.

| Client guide | CLI ID | Project install | Native reviewer test |
|---|---|---|---|
| [OpenAI Codex](platforms/codex.md) | `codex` | Pass | Full support in the tested session |
| [Claude Code](platforms/claude-code.md) | `claude-code` | Pass | Not verified |
| [Gemini CLI](platforms/gemini-cli.md) | `gemini-cli` | Pass | Not verified |
| [Cursor](platforms/cursor.md) | `cursor` | Pass | Not verified |
| [OpenCode](platforms/opencode.md) | `opencode` | Pass | Not verified |
| [GitHub Copilot](platforms/github-copilot.md) | `github-copilot` | Pass | Not verified |
| [Antigravity](platforms/antigravity.md) | `antigravity` | Pass | Not verified |
| [Windsurf](platforms/windsurf.md) | `windsurf` | Pass | Not verified |
| [Cline](platforms/cline.md) | `cline` | Pass | Not verified. Client restrictions apply. |
| [Roo Code](platforms/roo-code.md) | `roo` | Pass | Legacy installation only. Not verified. |

## Interpret support in the active session

- **Full support** requires a working Python environment and native workers that receive separate briefs and return independently reviewable responses. Codex retested Pocket Pages with three native reviewers on 0.2.0. On 0.1.0, Codex completed a 100-person run in 35 batches. The installed release candidate also completed a separate three-worker review.
- **Limited support** applies when local helpers can run but independent dispatch is unavailable. Initialization, generation, comparison and reporting are still available. Only an explicitly accepted single-agent simulation may proceed without workers. Its native count stays zero.
- **Not verified** means there is no live evidence for the client or session in question. Check its tool list, delegation permission and context isolation. A fresh quick review can establish whether dispatch works.

The host orchestrates workers. No Python script can inspect an arbitrary chat tool list. Doctor uses session environment hints and an optional explicit client ID. Missing or conflicting hints produce `unknown`. The host reports its actual tool observation with `--native available --slots N`, or `--native unavailable`. The reported capacity is capped by the project configuration. Verify actual starts and successful returns in the run ledger.

A maximum of 100 profiles per evaluation is independent of simultaneous worker slots. A retry can increase the total number of worker starts. See [the acceptance record](acceptance.md) and [the Skills CLI client registry](https://github.com/vercel-labs/skills/blob/main/docs/agents.md).

## Platforms

Use Python 3.11+ on macOS, Linux or Windows. POSIX shells and PowerShell have separate safe delivery instructions. The [workflow](../.github/workflows/validate.yml) exercises the offline suite across all three runner families. See [actual workflow runs](https://github.com/Dhanabhon/persona-swarm/actions/workflows/validate.yml) for platform results. Live Codex evaluations and the ten local Skills CLI installation checks were performed on macOS.
