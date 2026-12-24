"""Operator-defined equivalence, scoped to one locator or one business proposition."""

from collections import defaultdict
from unicodedata import normalize

from storage import require


def subject(text):
    # Preserve case, numbers, punctuation and negation. Never guess semantic equivalence.
    return " ".join(normalize("NFC", text).split())


def claim_id(topic, item):
    return topic, item["key"], subject(item["subject"])


class Rules:
    def __init__(self, settings, review=None):
        self.aliases = {}
        self.claims = {}
        self.late_aliases = set()
        self.late_claims = []
        for source in (settings, review or {}):
            for a in source.get("aliases", []):
                pair = (a["locator"], a["from_key"])
                require(pair not in self.aliases, "Use unique, single-step finding aliases")
                self.aliases[pair] = a["to_key"]
                if source is not settings:
                    self.late_aliases.add(pair)
            for item in source.get("business_claims", []):
                dest = claim_id(item["topic"], item)
                names = set()
                for variant in [item, *item["variants"]]:
                    src = claim_id(item["topic"], variant)
                    require(src not in self.claims, "Duplicate or chained business claim")
                    self.claims[src] = dest, variant.get("orientation") == "opposite"
                    names.add(src)
                if source is not settings:
                    self.late_claims.append((names - {dest}) or {dest})
        require(
            all((loc, dest) not in self.aliases for (loc, _), dest in self.aliases.items()),
            "Use unique, single-step finding aliases",
        )
        targets = {}
        for (topic, key, text), _ in self.claims.values():
            require(
                targets.setdefault((topic, key), text) == text,
                "Use one canonical proposition per topic and key",
            )
        self.targets = targets

    def key(self, loc, key):
        return self.aliases.get((loc, key), key)

    def position(self, item):
        src = claim_id(item["topic"], item)
        target, flip = self.claims.get(src, (src, False))
        stance = item["stance"]
        if flip:
            stance = {"support": "counter", "counter": "support"}[stance]
        return (*target, stance)

    def verify_matches(self, agents):
        if not (self.late_aliases or self.late_claims):
            return
        found, claims = set(), set()
        for _, task in tasks(agents):
            loc = {x["id"]: x["locator"] for x in task["evidence"]}
            found.update(
                (loc[x["evidence_id"]], x["key"]) for x in task["checks"] + task["findings"]
            )
            claims.update(
                claim_id(x["topic"], x) for x in task.get("business", {}).get("signals", [])
            )
        require(
            self.late_aliases <= found,
            "Alias must reference a finding or check at its exact locator",
        )
        require(
            all(names <= claims for names in self.late_claims),
            "Business claim must reference a returned subject",
        )


def tasks(agents):
    for agent in agents:
        for task in (agent["result"] or {}).get("tasks", []):
            yield agent, task


def candidates(agents):
    criteria = defaultdict(set)
    phrases = defaultdict(set)
    for _, task in tasks(agents):
        loc = {x["id"]: x["locator"] for x in task["evidence"]}
        for item in task["findings"] + task["checks"]:
            criteria[loc[item["evidence_id"]]].add(item["key"])
        for item in task.get("business", {}).get("signals", []):
            phrases[item["topic"], item["key"]].add(subject(item["subject"]))
    return {
        "same_locator": [
            {"locator": loc, "keys": sorted(keys)}
            for loc, keys in sorted(criteria.items())
            if len(keys) > 1
        ],
        "business_subjects": [
            {"topic": topic, "key": key, "subjects": sorted(items)}
            for (topic, key), items in sorted(phrases.items())
        ],
    }
