#!/usr/bin/env python3
"""Validate .coderabbit.yaml against the CodeRabbit schema and assert quiet settings.

    python3 scripts/validate.py                  check the configuration
    python3 scripts/validate.py --update-schema  store the published schema in the repository

The check uses the stored schema and needs no network. While the repository holds none, it downloads
the published one.
"""
import json
import sys
import urllib.request
from pathlib import Path

import jsonschema
import yaml

SCHEMA_URL = "https://coderabbit.ai/integrations/schema.v2.json"
SCHEMA_FILE = Path("schema/coderabbit.v2.json")
UPDATE_FLAG = "--update-schema"
QUIET = {
    ("reviews", "auto_review", "enabled"): False,
    ("reviews", "high_level_summary"): False,
    ("reviews", "review_status"): False,
    ("reviews", "poem"): False,
    ("chat", "auto_reply"): False,
}


def download_schema() -> dict:
    with urllib.request.urlopen(SCHEMA_URL, timeout=30) as r:
        return json.load(r)


def load_schema() -> dict:
    if SCHEMA_FILE.is_file():
        return json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
    return download_schema()


def update_schema() -> int:
    """Store the published schema, one key per line so that a pull request shows what changed."""
    schema = download_schema()
    jsonschema.Draft7Validator.check_schema(schema)
    text = json.dumps(schema, indent=2, ensure_ascii=False) + "\n"
    if SCHEMA_FILE.is_file() and SCHEMA_FILE.read_text(encoding="utf-8") == text:
        print(f"{SCHEMA_FILE} is up to date")
        return 0
    SCHEMA_FILE.parent.mkdir(exist_ok=True)
    SCHEMA_FILE.write_text(text, encoding="utf-8")
    print(f"{SCHEMA_FILE} updated")
    return 0


def validate() -> int:
    with open(".coderabbit.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    schema = load_schema()
    errors = [f"schema: {'/'.join(map(str, e.path))}: {e.message}"
              for e in jsonschema.Draft7Validator(schema).iter_errors(config)]
    for path, want in QUIET.items():
        node = config
        for key in path:
            node = node.get(key) if isinstance(node, dict) else None
        if node is not want:
            errors.append(f"quiet: {'.'.join(path)} must be {want}, got {node!r}")
    for e in errors:
        print(f"::error file=.coderabbit.yaml::{e}")
    print("OK" if not errors else f"{len(errors)} error(s)")
    return 1 if errors else 0


def main(args: list[str]) -> int:
    if args == [UPDATE_FLAG]:
        return update_schema()
    if args:
        print(f"usage: validate.py [{UPDATE_FLAG}]", file=sys.stderr)
        return 2
    return validate()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
