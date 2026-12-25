# Persona Swarm for Claude Code

The [Claude Code skills guide](https://code.claude.com/docs/en/skills) explains project-local slash commands. The folder name determines the command.

## Install once for your account

Use `npx skills add Dhanabhon/persona-swarm --skill persona-swarm -g -a claude-code` or keep a working installation. The optional [Manager preview](../installation.md#optional-persona-swarm-manager) targets `~/.claude/skills/persona-swarm`. Confirm discovery in a new session. Account installations need no second project copy. When testing Manager, run `/persona-swarm doctor` and check the `skill` and `python` paths. Expect `manager.state` to be `active` when using the recorded interpreter.

## Install in the project

Run this command from the product project with Node.js and npx available.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -a claude-code
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) targets `.claude/skills/persona-swarm/`. For a manual installation, copy the entire `skills/persona-swarm/` directory from the release to `.claude/skills/persona-swarm/` in the product project. Preserve any existing copy.

## Check the installation

Try `/persona-swarm doctor` in the product folder. Reuse a working Python 3.11+ environment. The following terminal commands are only for users who want a separate project environment with the project-local installation.

```sh
python .claude/skills/persona-swarm/scripts/setup_runtime.py --project .
```

[Activate the project environment](../installation.md), then run the local checks.

```sh
python .claude/skills/persona-swarm/scripts/doctor.py --project . --runtime claude-code
```

On a fresh project, expect `ok` to be true and `project_state` to be `needs_init`. The doctor leaves `native.tool` at `unknown` until the operator checks the live session. Resolve any reported issues before continuing.

## Use the skill

Open Claude Code at the project root. Use `/persona-swarm` in the Claude Code prompt.

```text
/persona-swarm init --preset landing-page
```

Fill in the participant brief in `.persona-swarm/product.md`. Keep private brand guidance in `.persona-swarm/brand.md`. With a sanitized, project-relative `screens.md`, send a second prompt.

```text
/persona-swarm quick --evidence screens.md
Delegate one isolated reviewer per eligible persona. Stop if independent delegation is unavailable.
```

[Claude Code subagents](https://code.claude.com/docs/en/sub-agents) can return a short summary. Ask each reviewer for the complete worker JSON or a private delivery receipt. Keep the operator in the main conversation to validate each reply and manage retries.

If the command is missing, check `.claude/skills/persona-swarm/SKILL.md` and restart the session. A personal skill with the same name can affect selection. Inspect the active copy before dispatch.

[Compatibility and test status](../compatibility.md) · [Troubleshooting](../troubleshooting.md)
