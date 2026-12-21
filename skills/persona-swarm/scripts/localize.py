"""Translate bundled display text without modifying the evaluation snapshot."""

import json
import re
from functools import cache
from pathlib import Path

_SOURCE = re.compile(
    r"([a-z][a-z0-9-]*\.md) and configured audience/context\. "
    r"Simulated assumptions, variant (\d+)\. Guide ([a-f0-9]{12})"
)
_WINDOW = re.compile(r" I have a (\d+)-minute window before I must switch tasks\.$")


@cache
def _catalog():
    path = Path(__file__).resolve().parents[1] / "assets" / "th.json"
    return json.loads(path.read_text(encoding="utf-8"))


def localized(text: str, lang: str) -> str:
    """Translate exact defaults and preserve the user's part of a generated context."""
    if lang != "th":
        return text
    catalog = _catalog()
    if text in catalog["fields"]:
        return catalog["fields"][text]
    if match := _SOURCE.fullmatch(text):
        filename, variant, guide = match.groups()
        return (
            f"{filename} และกลุ่มเป้าหมายกับบริบทที่กำหนดไว้ · สมมติฐานจำลองแบบที่ {variant} · รหัสคู่มือ {guide}"
        )
    # Earlier snapshots added a time limit. Current ones add a situation and priority.
    window = _WINDOW.search(text)
    context = text[: window.start()] if window else text
    extra = f" ฉันมีเวลา {window[1]} นาทีก่อนต้องเปลี่ยนไปทำงานอื่น" if window else ""
    for group in ("priorities", "environments"):
        for sentence, label in catalog[group].items():
            if context.endswith(" " + sentence):
                context = context.removesuffix(" " + sentence)
                extra = " " + label + extra
                break
    for variant, translation in catalog["variants"].items():
        if context != variant and not context.endswith(" " + variant):
            continue
        prefix = context.removesuffix(variant)
        for audience, label in catalog["audiences"].items():
            if prefix.startswith(audience + " "):
                prefix = f"กลุ่มเป้าหมายคือ{label} ·" + prefix.removeprefix(audience)
                break
        return prefix + translation + extra
    return catalog["audiences"].get(context, context) + extra
