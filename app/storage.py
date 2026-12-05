import csv
import json
from pathlib import Path
from threading import RLock

from app.schemas import Component, Build


DATA_DIR = Path(__file__).resolve().parent.parent / "data"

COMPONENTS_FILE = DATA_DIR / "components.csv"
BUILDS_FILE = DATA_DIR / "builds.csv"

COMPONENT_FIELDS = [
    "id",
    "name",
    "category",
    "price",
    "power",
    "socket",
    "memory_type",
    "length",
    "max_gpu_length",
    "psu_power",
    "form_factor",
]

BUILD_FIELDS = [
    "id",
    "name",
    "component_ids",
]

storage_lock = RLock()


def read_csv(path):
    with storage_lock:
        with open(path, "r", encoding="utf-8-sig", newline="") as file:
            lines = (line for line in file if line.strip())
            return list(csv.DictReader(lines))


def write_csv(path, fields, rows):
    with storage_lock:
        temp_path = path.with_suffix(".tmp")

        with open(
            temp_path, "w", encoding="utf-8", newline=""
        ) as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

        temp_path.replace(path)


def get_components():
    rows = read_csv(COMPONENTS_FILE)
    components = []

    for row in rows:
        cleaned = {
            key: value if value != "" else None
            for key, value in row.items()
        }

        components.append(Component.model_validate(cleaned))

    return components


def save_components(components):
    rows = [
        component.model_dump(mode="json")
        for component in components
    ]

    write_csv(COMPONENTS_FILE, COMPONENT_FIELDS, rows)


def get_builds():
    rows = read_csv(BUILDS_FILE)
    builds = []

    for row in rows:
        row["component_ids"] = json.loads(row["component_ids"])
        builds.append(Build.model_validate(row))

    return builds


def save_builds(builds):
    rows = []

    for build in builds:
        row = build.model_dump()
        row["component_ids"] = json.dumps(row["component_ids"])
        rows.append(row)

    write_csv(BUILDS_FILE, BUILD_FIELDS, rows)


def next_id(items):
    return max((item.id for item in items), default=0) + 1
