# Persona Swarm for Roo Code (legacy)

**Legacy only.** The [archived Roo Code repository](https://github.com/RooCodeInc/Roo-Code) reports that the extension shut down. These instructions are for an existing working installation. For a new setup, choose an active client in the [compatibility table](../compatibility.md). Installing the skill cannot restore a discontinued service.

## Install in the project

Run this command from the product project with Node.js and npx available.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -a roo
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) targets `.agents/skills/persona-swarm/`. For a manual installation, copy the entire `skills/persona-swarm/` directory from the release to `.roo/skills/persona-swarm/` in the product project. Preserve any existing copy. For the manual path, replace `.agents/skills/persona-swarm` with `.roo/skills/persona-swarm` in both commands below.

## Check the installation

Use Python 3.11 or later. Run setup once per project. Skip it if you already have a trusted Persona Swarm environment.

```sh
python .agents/skills/persona-swarm/scripts/setup_runtime.py --project .
```

[Activate the project environment](../installation.md), then run the local checks.

```sh
python .agents/skills/persona-swarm/scripts/doctor.py --project . --runtime roo
```

On a fresh project, expect `ok` to be true and `project_state` to be `needs_init`. The doctor leaves `native.tool` at `unknown` until the operator checks the live session. Resolve any reported issues before continuing.

## Use the skill

In a working legacy session, ask for the skill by name. Confirm that the agent loads the project copy using the [archived skills guide](https://roocodeinc.github.io/Roo-Code/features/skills/).

```text
Load persona-swarm and run init --preset landing-page in this workspace.
```

Fill in the participant brief in `.persona-swarm/product.md`. Keep private brand guidance in `.persona-swarm/brand.md`. With a sanitized, project-relative `screens.md`, send a second prompt.

```text
Use persona-swarm quick --evidence screens.md only if you can run isolated native reviewers.
Otherwise stop before dispatch and explain what is missing.
```

No native Roo Code evaluation is claimed here. If delegation is unavailable, use generation and offline report commands with existing data. A fork requires its own compatibility check.

If an older build only detects `.roo/skills/`, use the manual path. The Skills CLI target is `roo`. Its availability in the installer does not imply an active extension or backend.

[Compatibility and test status](../compatibility.md) · [Troubleshooting](../troubleshooting.md)
