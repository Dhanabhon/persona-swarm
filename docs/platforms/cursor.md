# Persona Swarm for Cursor

This guide covers the local editor. The [Cursor skills guide](https://cursor.com/docs/context/skills) describes project discovery and distinguishes local skills from remote and cloud environments.

## Install once for your account

Use `npx skills add Dhanabhon/persona-swarm --skill persona-swarm -g -a cursor` or keep a working installation. The optional [Manager preview](../installation.md#optional-persona-swarm-manager) targets `~/.cursor/skills/persona-swarm`. Confirm discovery in a new session. Account installations need no second project copy. When testing Manager, run `/persona-swarm doctor` and check the `skill` and `python` paths. Expect `manager.state` to be `active` when using the recorded interpreter.

## Install in the project

Run this command from the product project with Node.js and npx available.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -a cursor
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) targets `.agents/skills/persona-swarm/`. For a manual installation, copy the entire `skills/persona-swarm/` directory from the release to `.agents/skills/persona-swarm/` in the product project. Preserve any existing copy.

## Check the installation

Try `/persona-swarm doctor` in the product folder. Reuse a working Python 3.11+ environment. The following terminal commands are only for users who want a separate project environment with the project-local installation.

```sh
python .agents/skills/persona-swarm/scripts/setup_runtime.py --project .
```

[Activate the project environment](../installation.md), then run the local checks.

```sh
python .agents/skills/persona-swarm/scripts/doctor.py --project . --runtime cursor
```

On a fresh project, expect `ok` to be true and `project_state` to be `needs_init`. The doctor leaves `native.tool` at `unknown` until the operator checks the live session. Resolve any reported issues before continuing.

## Use the skill

Open the product folder in the editor. In Agent chat, type `/` and select the project skill.

```text
/persona-swarm init --preset landing-page
```

Fill in the participant brief in `.persona-swarm/product.md`. Keep private brand guidance in `.persona-swarm/brand.md`. With a sanitized, project-relative `screens.md`, send a second prompt.

```text
/persona-swarm quick --evidence screens.md
Use a fresh reviewer context per persona and return each result to this chat.
```

Check the available [subagents](https://cursor.com/docs/context/subagents) for this session. A reviewer with read-only tools can return complete JSON to the operator for manual submission. The operator handles all local result writes.

If discovery fails, verify that the open workspace contains the skill. `.cursor/skills/persona-swarm/` is another supported editor location. In a remote session, ensure the skill, interpreter and approved evidence are all available on that host.

[Compatibility and test status](../compatibility.md) · [Troubleshooting](../troubleshooting.md)
