# Persona Swarm for Google Antigravity

Use a local Antigravity workspace. The [Antigravity skills guide](https://antigravity.google/docs/skills/) documents a shared project folder for the app and CLI. Local-only files are unavailable to a remote agent without explicit provisioning.

## Install in the project

Run this command from the product project with Node.js and npx available.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -a antigravity
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) targets `.agents/skills/persona-swarm/`. For a manual installation, copy the entire `skills/persona-swarm/` directory from the release to `.agents/skills/persona-swarm/` in the product project. Preserve any existing copy.

## Check the installation

Use Python 3.11 or later. Run setup once per project. Skip it if you already have a trusted Persona Swarm environment.

```sh
python .agents/skills/persona-swarm/scripts/setup_runtime.py --project .
```

[Activate the project environment](../installation.md), then run the local checks.

```sh
python .agents/skills/persona-swarm/scripts/doctor.py --project . --runtime antigravity
```

On a fresh project, expect `ok` to be true and `project_state` to be `needs_init`. The doctor leaves `native.tool` at `unknown` until the operator checks the live session. Resolve any reported issues before continuing.

## Use the skill

In the local app, type `/` in the prompt box and select the skill. In the Antigravity CLI, run `/skills reload` after installation.

```text
/persona-swarm init --preset landing-page
```

Fill in the participant brief in `.persona-swarm/product.md`. Keep private brand guidance in `.persona-swarm/brand.md`. With a sanitized, project-relative `screens.md`, send a second prompt.

```text
/persona-swarm quick --evidence screens.md
Give each local subagent one persona. Keep the product read-only and report actual starts.
```

[Antigravity subagents](https://antigravity.google/docs/subagents/) may work in a separate worktree. If a worker cannot access the original project inbox, send its assigned evidence inline and ask it to return complete JSON to the operator. Keep the saved run under one project.

If the CLI is the intended installation target, the Skills CLI also lists `-a antigravity-cli`. Both targets use `.agents/skills/` for project installs. Check for a duplicate skill in an ancestor folder before installing again.

[Compatibility and test status](../compatibility.md) · [Troubleshooting](../troubleshooting.md)
