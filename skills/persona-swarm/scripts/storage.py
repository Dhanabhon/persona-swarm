"""Local-only validation, confined paths and atomic UTF-8 I/O."""

import json
import os
import re
import stat
import tempfile
import time
from contextlib import contextmanager
from functools import cache
from hashlib import sha256
from pathlib import Path, PureWindowsPath

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def slug(value):
    require(
        isinstance(value, str) and re.fullmatch("[a-z][a-z0-9-]*", value),
        f"Invalid ID {value!r}, use a lower-case slug",
    )
    return value


def _reserved_windows_name(name):
    if hasattr(os.path, "isreserved"):
        return os.path.isreserved(name)
    # Python 3.11 and 3.12 do not include stream names or trailing dots in is_reserved().
    return ":" in name or name.endswith((" ", ".")) or PureWindowsPath(name).is_reserved()


def _link(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or (
        os.name == "nt" and info.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT
    )


def confined(base, *parts):
    """Reject links at every level, including dangling links on output paths."""
    path = base
    for part in parts:
        relative = Path(part)
        require(not relative.anchor and ".." not in relative.parts, f"Use a path inside {base}")
        for component in relative.parts:
            if os.name == "nt":
                require(
                    not _reserved_windows_name(component), f"Reserved Windows path {component!r}"
                )
            path = path / component
            require(not _link(path), f"Remove symlink or junction at {path}")
    require(path.resolve().is_relative_to(base.resolve()), f"Path outside {base}")
    return path


def atomic(path, data):
    body = (
        data
        if isinstance(data, str)
        else json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf8", newline="\n", dir=path.parent, delete=False
    ) as f:
        try:
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def digest(data):
    return sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def _unique(pairs):
    result = {}
    for key, value in pairs:
        require(
            isinstance(key, str) and key not in result,
            f"Duplicate or non-string key {key!r}, specify each field once",
        )
        result[key] = value
    return result


def parse(text):
    data = json.loads(text, object_pairs_hook=_unique)
    json.dumps(data, allow_nan=False)
    return data


def read(path):
    return parse(path.read_text(encoding="utf8"))


class SafeLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        return _unique(self.construct_pairs(node, deep=deep))

    def compose_node(self, parent, index):
        require(not self.check_event(yaml.AliasEvent), "Replace YAML aliases with explicit values")
        return super().compose_node(parent, index)


def load_yaml(text, path):
    try:
        data = yaml.load(text, Loader=SafeLoader)
        require(isinstance(data, dict), "Use a YAML mapping")
        json.dumps(data, allow_nan=False)
        return data
    except (TypeError, ValueError, yaml.YAMLError) as exc:
        raise ValueError(f"{path}: fix YAML keys and quote dates/version numbers. {exc}") from exc


@cache
def validators():
    schemas = {p.name.split(".")[0]: read(p) for p in (ROOT / "schemas").glob("*.schema.json")}
    registry = Registry().with_resources(
        (s["$id"], Resource.from_contents(s)) for s in schemas.values()
    )
    result = {}
    for key, schema in schemas.items():
        Draft202012Validator.check_schema(schema)
        result[key] = Draft202012Validator(
            schema, registry=registry, format_checker=FormatChecker()
        )
    return result


def validate(name, data):
    error = next(validators()[name].iter_errors(data), None)
    if error:
        raise ValueError(
            f"{name}{error.json_path[1:]}: {error.message}. Correct this field per schemas/{name}.schema.json"
        )
    return data


# Defense in depth only. The orchestrator must supply de-identified inputs.
SECRET = re.compile(
    r"(?i)\b(?:bearer\s+\S+|(?:api[_-]?key|token|secret|password|authorization)\s*[:=]\s*[^\s&]+|(?:sk-|ghp_|github_pat_)[\w-]{10,}|[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?:\+?66|0)[689](?:[ -]?\d){8}\b)"
)


def clean(data):
    if isinstance(data, str):
        return SECRET.sub("[redacted]", data)
    if isinstance(data, dict):
        return {k: clean(v) for k, v in data.items()}
    if isinstance(data, list):
        return [clean(v) for v in data]
    return data


class Project:
    def __init__(self, project):
        self.root = Path(project).expanduser().resolve(strict=True)
        require(self.root.is_dir(), "Pass --project pointing to an existing directory")
        self.home = confined(self.root, ".persona-swarm")

    def path(self, *parts):
        return confined(self.root, ".persona-swarm", *parts)

    def run(self, run_id, *parts):
        require(
            isinstance(run_id, str) and re.fullmatch(r"\d{4}-\d\d-\d\d_\d{3,}", run_id),
            "Use an existing run ID like 2026-12-21_001",
        )
        return self.path("runs", run_id, *parts)

    @contextmanager
    def lock(self):
        self.home.mkdir(exist_ok=True, mode=0o700)
        with self.path(".lock").open("a+b") as lock:
            if os.name == "nt":
                import msvcrt

                lock.seek(0)
                # LK_LOCK tries only once per second, starving a burst of short deliveries.
                deadline = time.monotonic() + 60
                while True:
                    try:
                        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                        break
                    except PermissionError:
                        if time.monotonic() >= deadline:
                            raise
                        time.sleep(0.02)
                try:
                    yield
                finally:
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX)
                yield
