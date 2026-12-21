"""Preset inheritance and file-backed, revisable simulated profiles."""

import re
import unicodedata
from collections import Counter, defaultdict
from copy import deepcopy

import yaml
from storage import ROOT, atomic, clean, confined, digest, load_yaml, read, require, slug, validate

MAX_AGENTS = 100
SWARM_WEIGHTS = {
    "buyer": 15,
    "customer": 15,
    "brand": 3,
    "first-time-user": 15,
    "power-user": 10,
    "price-sensitive": 10,
    "privacy-conscious": 10,
    "accessibility": 7,
    "churned-customer": 8,
    "decision-maker": 7,
}
DEFAULTS = {
    "version": 1,
    "evaluation": {
        "mode": "full",
        "language": "en",
        "max_concurrent_agents": 6,
        "default_agents": 30,
        "max_agents": MAX_AGENTS,
        "response_tokens": 900,
        "saturation_window": 10,
    },
    "memory": {"enabled": True, "reuse_personas": True, "compare_previous_run": True},
    "output": {
        "formats": ["markdown", "json", "html"],
        "generate_backlog": True,
        "generate_dashboard": True,
    },
    "safety": {"read_only": True, "allow_real_transactions": False},
}
ROUTES = {
    "quick": ["concept-validation"],
    "pricing": ["pricing"],
    "ux": ["onboarding", "usability"],
    "brand": ["brand-consistency"],
}
FIELDS = [
    "background",
    "knowledge",
    "goals",
    "motivations",
    "frustrations",
    "alternative",
    "constraints",
    "decision_criteria",
]


def merge(base, extra):
    data = deepcopy(base)
    for key, value in extra.items():
        if isinstance(data.get(key), dict) and isinstance(value, dict):
            data[key] = merge(data[key], value)
        else:
            data[key] = deepcopy(value)
    return data


def preset(name):
    path = confined(ROOT, "presets", slug(name) + ".yaml")
    require(
        path.is_file(), f"product.type: unknown preset {name}, choose a name from presets/*.yaml"
    )
    return validate("config", load_yaml(path.read_text(encoding="utf8"), path))


def resource(p, folder, key):
    leaf = slug(key) + ".md"
    path = p.path("custom", folder, leaf)
    builtin = confined(ROOT, folder, leaf)
    if not path.is_file():
        path = builtin
    else:
        require(
            not builtin.exists(),
            f"custom/{folder}/{key}: choose a new name instead of overriding a built-in",
        )
    require(
        path.is_file(),
        f"{folder}.{key}: unknown reference, create custom/{folder}/{leaf} or fix the slug",
    )
    raw = path.read_text(encoding="utf8")
    match = re.fullmatch(r"---\n(.*?)\n---\n(.+)", raw, re.DOTALL)
    require(match and match[2].strip(), f"{path}: add YAML frontmatter and role or task guidance")
    return clean(load_yaml(match[1], path)), clean(match[2].strip())


def scenario(p, name):
    fields, guide = resource(p, "scenarios", name)
    result = validate("scenario", {**fields, "id": name, "guide": guide})
    for role in result["roles"]:
        if role != "*":
            resource(p, "personas", role)
    return result


def role_data(p, key):
    fields, guide = resource(p, "personas", key)
    require(set(fields) == set(FIELDS + ["variants"]), f"personas.{key}: use {FIELDS} and variants")
    variants = fields.pop("variants")
    require(
        isinstance(variants, list)
        and variants
        and all(isinstance(x, str) and x.strip() for x in variants + list(fields.values())),
        f"personas.{key}: use nonempty strings and a nonempty list of variants",
    )
    require(len(set(variants)) == len(variants), f"personas.{key}: use distinct variants")
    return fields, variants, guide


def _check_counts(items, maximum):
    seen = set()
    for i, item in enumerate(items):
        key = item["type"]
        require(key not in seen, f"personas[{i}].type: duplicate {key}, combine counts")
        seen.add(key)
        require(
            type(item["count"]) is int and item["count"] > 0,
            f"personas[{i}].count: use a positive integer",
        )
    total = sum(item["count"] for item in items)
    require(
        1 <= total <= maximum <= MAX_AGENTS,
        f"personas: {total} requested, evaluation.max_agents allows 1–{maximum} (hard limit {MAX_AGENTS}). Reduce the cohort or change mode",
    )


def _allocate(items, size):
    """Give each role a seat when possible, then fill the largest quota gaps."""
    weight = sum(item["count"] for item in items)
    counts = [int(size >= len(items))] * len(items)
    for _ in range(size - sum(counts)):
        seat = max(range(len(items)), key=lambda i: size * items[i]["count"] - weight * counts[i])
        counts[seat] += 1
    return [dict(item, count=count) for item, count in zip(items, counts) if count]


def _cohort(items, settings, explicit, agents):
    mode = settings["mode"]
    if agents is not None:
        require(mode == "custom", "Use --agents only with custom mode")
        require(
            type(agents) is int and 1 <= agents <= MAX_AGENTS,
            "--agents must be an integer from 1 to 100",
        )
    if mode == "quick":
        selected = [x for x in items if x["type"] in {"buyer", "customer", "brand"}]
        return [dict(x, count=1) for x in (selected or items[:3])]
    if mode in ("pricing", "ux", "brand") or (
        explicit and mode in ("full", "custom") and agents is None
    ):
        return items
    sizes = {
        "standard": 10,
        "full": settings["default_agents"],
        "deep": 50,
        "swarm": MAX_AGENTS,
        "custom": agents,
    }
    size = sizes[mode]
    require(size is not None, "custom mode requires --agents 1–100 or a project personas list")
    if not explicit:
        items = [{"type": role, "count": count} for role, count in SWARM_WEIGHTS.items()]
    return _allocate(items, size)


def config(
    p, preset_name=None, language=None, product_version=None, scenarios=None, mode=None, agents=None
):
    path = p.path("config.yaml")
    require(path.is_file(), "Missing .persona-swarm/config.yaml. Run init first")
    local = load_yaml(path.read_text(encoding="utf8"), path)
    require(isinstance(local.get("product", {}), dict), "product: use a mapping")
    name = preset_name or local.get("product", {}).get("type", "saas")
    data = merge(merge(DEFAULTS, preset(name)), local)
    validate("config", data)
    overrides = {"product": {"type": name}, "evaluation": {}}
    if language:
        overrides["evaluation"]["language"] = language
    if mode:
        overrides["evaluation"]["mode"] = mode
    if product_version:
        overrides["product"]["version"] = product_version
    data = validate("config", clean(merge(data, overrides)))
    if data["evaluation"]["mode"] == "comprehensive":
        data["evaluation"]["mode"] = "full"
    settings = data["evaluation"]
    for key, value in settings.items():
        if key not in ("mode", "language", "weights"):
            require(type(value) is int, f"evaluation.{key}: use an integer")
    _check_counts(data["personas"], MAX_AGENTS)
    original = {item["type"] for item in data["personas"]}
    data["personas"] = _cohort(data["personas"], settings, "personas" in local, agents)
    _check_counts(data["personas"], settings["max_agents"])
    for key in sorted(original | {item["type"] for item in data["personas"]}):
        role_data(p, key)
    for name in data["scenarios"]:
        scenario(p, name)
    if scenarios:
        data["scenarios"] = scenarios
        validate("config", data)
        for name in scenarios:
            scenario(p, name)
    return data


def brief(p, name):
    path = p.path(name + ".md")
    if not path.exists():
        return ""
    body = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf8"), flags=re.DOTALL)
    return clean(re.sub(r"^# (Product|Brand) brief\s*$", "", body, flags=re.MULTILINE).strip())


def initialize(p, preset_name=None, name=None, language=None):
    path = p.path("config.yaml")
    if not path.exists():
        selected = preset_name or "saas"
        preset(selected)
        data = {"version": 1, "product": {"name": clean(name or p.root.name), "type": selected}}
        if language:
            data["evaluation"] = {"language": language}
        atomic(path, yaml.safe_dump(data, allow_unicode=True, sort_keys=False))
    files = {
        ".gitignore": "*\n!.gitignore\n",
        "product.md": "# Product brief\n\n<!-- Public context only. Describe the decision, version, audience, starting point, task, visible success and constraints. No secrets. -->\n",
        "brand.md": "# Brand brief\n\n<!-- Private to Brand. Add an approved promise, tone and observable touchpoints, or leave blank. -->\n",
    }
    for leaf, body in files.items():
        if not p.path(leaf).exists():
            atomic(p.path(leaf), body)
    return {
        "config": config(p),
        "missing": [key + ".md" for key in ("product", "brand") if not brief(p, key)],
    }


# Vary a concrete situation and decision habit independently of the role's own variants.
ENVIRONMENTS = (
    "I may be interrupted before I finish.",
    "I have to explain the process to someone who cannot see it.",
    "I have no one nearby to ask for help.",
    "I have limited space to keep supporting materials open.",
    "I am comparing several similar offers side by side.",
    "I am moving away from a familiar routine.",
    "I need to coordinate this decision with someone in another location.",
    "I may need to revisit this decision after the terms change.",
    "I am working in a public place where other people can see what I do.",
    "I need to follow the process in a language I read slowly.",
)
PRIORITIES = (
    "I look for confirmation before moving on.",
    "I want to know how to reverse a choice before making it.",
    "I prefer an option I can try in small steps.",
    "I check what happens if the usual process fails.",
    "I want a clear distinction between required and optional steps.",
    "I check whether a second person could reproduce the same result.",
    "I want to understand what I would have to maintain over time.",
    "I weigh the effort of switching against the benefit of the change.",
    "I look for a concrete example that matches my situation.",
    "I check the exceptions before trusting a broad claim.",
)


def _context(variants, index):
    cycle, position = divmod(index, len(variants))
    if cycle == 0:
        return variants[position]
    # Walk a diagonal first, so even small cohorts vary on both axes.
    group, setting = divmod(cycle - 1, len(ENVIRONMENTS))
    habit = (setting + group) % len(PRIORITIES)
    return " ".join([variants[position], ENVIRONMENTS[setting], PRIORITIES[habit]])


def _normalized(text):
    folded = unicodedata.normalize("NFKC", text).casefold()
    return "".join(ch for ch in folded if unicodedata.category(ch)[0] in "LM")


def diversity(people):
    """Compare substantive profile fields, ignoring labels, case, punctuation and numbers."""
    groups = defaultdict(list)
    for person in people:
        signature = tuple(_normalized(person.get(key, "")) for key in (*FIELDS, "context"))
        groups[signature].append(person["id"])
    return {
        "total": len(people),
        "unique": len(groups),
        "duplicates": [ids for ids in groups.values() if len(ids) > 1],
        "roles": dict(Counter(person["type"] for person in people)),
    }


def generate(p, cfg, quick=False):
    items = cfg["personas"]
    if quick:
        items = _cohort(items, {"mode": "quick"}, True, None)
    _check_counts(items, cfg["evaluation"].get("max_agents", MAX_AGENTS))
    memory = cfg["memory"]
    profiles = []
    writes = []
    for item in items:
        role = item["type"]
        fields, variants, guide = role_data(p, role)
        slots = []
        for index in range(item["count"]):
            identity = f"{role}-{index + 1:03}"
            path = p.path("personas", identity + ".json") if memory["enabled"] else None
            old = None
            if path and path.is_file():
                old = validate("persona", read(path))
                require(
                    old["id"] == identity and old["type"] == role,
                    f"personas/{identity}.json: identity mismatch",
                )
            slots.append((identity, path, old))
        # Rotate the whole role together so a newly added slot cannot duplicate a prior one.
        offset = 0
        if not memory["reuse_personas"]:
            offset = max((old["revision"] for _, _, old in slots if old), default=0)
        for variant, (identity, path, old) in enumerate(slots, start=offset):
            context = " ".join(
                filter(
                    None,
                    [
                        cfg["product"].get("audience"),
                        item.get("context"),
                        _context(variants, variant),
                    ],
                )
            )
            source = f"{role}.md and configured audience/context. Simulated assumptions, variant {variant + 1}. Guide {digest(guide)[:12]}"
            profile = validate(
                "persona",
                dict(id=identity, type=role, revision=1, **fields, source=source, context=context),
            )
            if old:
                profile["revision"] = old["revision"]
                if old != profile:
                    profile["revision"] += 1
            if path and old != profile:
                writes.append((path, profile))
            profiles.append(profile)
    duplicates = diversity(profiles)["duplicates"]
    require(
        not duplicates,
        f"Duplicate personas {duplicates}. Vary the situation or decision criteria beyond names and numbers",
    )
    for path, profile in writes:
        atomic(path, profile)
    return profiles
