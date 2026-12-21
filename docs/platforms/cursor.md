# Persona Swarm for Cursor

This guide covers the local editor. The [Cursor skills guide](https://cursor.com/docs/context/skills) describes project discovery and distinguishes local skills from remote and cloud environments.

## Install in the project

Run this command from the product project with Node.js and npx available.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -a cursor
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) targets `.agents/skills/persona-swarm/`. For a manual installation, copy the entire `skills/persona-swarm/` directory from the release to `.agents/skills/persona-swarm/` in the product project. Preserve any existing copy.

## Check the installation

Use Python 3.11 or later. Run setup once per project. Skip it if you already have a trusted Persona Swarm environment.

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
