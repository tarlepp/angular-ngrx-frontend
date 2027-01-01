#!/usr/bin/env python3
"""
Workflow Validator Pins

Usage:
  make workflow-validator-pins

Inputs:
  --report               Print all the pins as a Markdown table.
  --get VALIDATOR ARCH   Print download URL, SHA-256 checksum and archive
                         member of one pin, separated with tabs.
  --inventory FILE       Inventory to read. Defaults to
                         scripts/workflow-validator-pins.json.
  Either --report or --get is required.

Environment:
  No script-specific environment variables.

Details:
  Validates the whole inventory of pinned actionlint, ShellCheck and zizmor
  releases before it prints anything. Unknown fields, duplicate keys, and URLs
  that do not match the pinned version are rejected.

Requirements:
  Python 3 with its standard library.

Effects:
  Only reads the inventory. Does not download anything.

Exit Status:
  0  The inventory is valid and the result was printed.
  1  The inventory is unreadable or invalid.
  2  Arguments are invalid.

Callers:
  Makefile target workflow-validator-pins, and the scripts audit-workflows.sh,
  lint-workflows.sh and shellcheck-lib.sh.
  Regression coverage: make test-workflow-validator-pins and make test-scripts.
"""

import argparse
import json
from pathlib import Path
import re
import sys


ARCHITECTURES = ("amd64", "arm64")
VALIDATORS = ("actionlint", "shellcheck", "zizmor")
DEFAULT_INVENTORY = Path(__file__).with_name("workflow-validator-pins.json")
CHECKSUM_PATTERN = re.compile(r"[0-9a-f]{64}")
VERSION_PATTERN = re.compile(r"v?[0-9]+\.[0-9]+\.[0-9]+")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _require_fields(value, expected, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")

    fields = set(value)
    missing = set(expected) - fields
    unknown = fields - set(expected)
    if unknown:
        raise ValueError(f"{label} has unknown field(s): {', '.join(sorted(unknown))}")
    if missing:
        raise ValueError(f"{label} is missing field(s): {', '.join(sorted(missing))}")


def _expected_url(validator, version, architecture):
    if validator == "actionlint":
        if version.startswith("v"):
            raise ValueError("actionlint version must not start with 'v'")
        return (
            "https://github.com/rhysd/actionlint/releases/download/"
            f"v{version}/actionlint_{version}_linux_{architecture}.tar.gz"
        )

    if not version.startswith("v"):
        raise ValueError(f"{validator} version must start with 'v'")

    if validator == "shellcheck":
        asset_architecture = "x86_64" if architecture == "amd64" else "aarch64"
        return (
            "https://github.com/koalaman/shellcheck/releases/download/"
            f"{version}/shellcheck-{version}.linux.{asset_architecture}.tar.gz"
        )

    target = "x86_64" if architecture == "amd64" else "aarch64"
    return (
        "https://github.com/zizmorcore/zizmor/releases/download/"
        f"{version}/zizmor-{target}-unknown-linux-gnu.tar.gz"
    )


def _expected_archive_member(validator, version):
    if validator == "actionlint":
        return "actionlint"
    if validator == "shellcheck":
        return f"shellcheck-{version}/shellcheck"
    return "zizmor"


def load_inventory(path):
    with path.open(encoding="utf-8") as inventory_file:
        inventory = json.load(inventory_file, object_pairs_hook=_unique_object)

    _require_fields(inventory, ("schema_version", "validators"), "inventory")
    if type(inventory["schema_version"]) is not int or inventory["schema_version"] != 1:
        raise ValueError("schema_version must be integer 1")

    validators = inventory["validators"]
    _require_fields(validators, VALIDATORS, "validators")

    for name in VALIDATORS:
        validator = validators[name]
        _require_fields(validator, ("version", "assets"), f"validators.{name}")
        version = validator["version"]
        if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
            raise ValueError(f"validators.{name}.version must be a stable X.Y.Z version")

        assets = validator["assets"]
        _require_fields(assets, ARCHITECTURES, f"validators.{name}.assets")
        for architecture in ARCHITECTURES:
            asset = assets[architecture]
            label = f"validators.{name}.assets.{architecture}"
            _require_fields(asset, ("archive_member", "url", "sha256"), label)
            if asset["archive_member"] != _expected_archive_member(name, version):
                raise ValueError(f"{label}.archive_member does not match the pinned release")
            if not isinstance(asset["url"], str) or asset["url"] != _expected_url(
                name, version, architecture
            ):
                raise ValueError(f"{label}.url does not match the pinned release and architecture")
            if not isinstance(asset["sha256"], str) or not CHECKSUM_PATTERN.fullmatch(
                asset["sha256"]
            ):
                raise ValueError(f"{label}.sha256 must be 64 lowercase hexadecimal characters")

    return inventory["validators"]


def _report(validators):
    print("| Validator | Version | Architecture | SHA-256 |")
    print("|---|---|---|---|")
    for name in VALIDATORS:
        validator = validators[name]
        for architecture in ARCHITECTURES:
            checksum = validator["assets"][architecture]["sha256"]
            print(f"| {name} | {validator['version']} | {architecture} | `{checksum}` |")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate and report workflow validator pins.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--report", action="store_true")
    mode.add_argument("--get", nargs=2, metavar=("VALIDATOR", "ARCH"))
    parser.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    args = parser.parse_args(argv)

    try:
        validators = load_inventory(args.inventory)
    except (OSError, ValueError) as error:
        print(f"Workflow validator pin inventory: {error}", file=sys.stderr)
        return 1

    if args.report:
        _report(validators)
        return 0

    validator, architecture = args.get
    if validator not in VALIDATORS:
        parser.error(f"unknown validator: {validator}")
    if architecture not in ARCHITECTURES:
        parser.error(f"unknown architecture: {architecture}")

    asset = validators[validator]["assets"][architecture]
    print(f"{asset['url']}\t{asset['sha256']}\t{asset['archive_member']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
