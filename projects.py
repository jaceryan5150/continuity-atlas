"""Project names select local directories. Lane names are data, never commands."""

from dataclasses import dataclass
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent / ".state" / "projects"


def valid_label(name):
    return isinstance(name, str) and bool(re.fullmatch(r"[a-z][a-z0-9_-]{0,30}", name))


def checked_lanes(names):
    if (not isinstance(names, list) or not 2 <= len(names) <= 24
            or not all(map(valid_label, names)) or len(set(names)) != len(names)):
        raise ValueError("Provide 2 to 24 distinct lane names. Use short lowercase labels.")
    return tuple(names)


@dataclass(frozen=True)
class Project:
    name: str
    directory: Path
    lanes: tuple[str, ...]


def project(name, *, create=None, root=ROOT):
    if (not valid_label(name)
            or re.fullmatch(r"con|prn|aux|nul|com[0-9]|lpt[0-9]", name)):
        raise ValueError("Choose a portable, lowercase project name up to 31 characters.")
    directory = root / name
    config = directory / "lanes.json"
    if root.is_symlink() or directory.is_symlink() or config.is_symlink():
        raise ValueError("Use a regular project directory and lane list.")
    if create is not None:
        lanes = checked_lanes(create)
        try:
            directory.mkdir(mode=0o700, parents=True, exist_ok=False)
        except FileExistsError as exc:
            raise ValueError("Project already exists. Launch it with --project.") from exc
        with config.open("x", encoding="utf-8") as out:
            out.write(json.dumps(lanes, indent=2) + "\n")
    elif not config.is_file():
        raise ValueError("Unknown project. Create it with start.py --init NAME --lanes one two")
    else:
        lanes = checked_lanes(json.loads(config.read_text(encoding="utf-8-sig")))
    return Project(name, directory, lanes)
