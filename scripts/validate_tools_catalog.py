#!/usr/bin/env python3
"""Validate a normalized tools catalog JSON.

Checks:
  - top-level object
  - required fields and types
  - allowed enum values for install.type/categories/flags
  - no null dependencies
  - categories_original preserved when available

Exit code is non-zero on validation errors. Warnings are informational only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ALLOWED_INSTALL_TYPES = {"git", "system", "curl", "unknown"}
ALLOWED_CATEGORIES = {
    "information_gathering",
    "network_scanning",
    "vulnerability_scanning",
    "web_application",
    "exploitation",
    "password_attacks",
    "wireless",
    "sniffing_spoofing",
    "forensics",
    "stress_testing_ddos",
    "social_engineering",
    "mobile_security",
    "privacy_anonymization",
    "maintaining_access",
    "post_exploitation",
    "remote_access",
    "platform_termux",
    "system_package",
    "runtime",
    "misc_security",
}
ALLOWED_KINDS = {"tool", "system_package", "runtime", "platform_bootstrap"}
ALLOWED_FLAGS = {
    "missing_version",
    "placeholder_package_manager",
    "missing_url",
    "ambiguous_category",
    "abuse_risk_review",
    "curl_install_review",
    "verified_repo",
    "version_verified",
    "stale",
    "superseded",
}
ALLOWED_STATUS = {"active", "excluded", "duplicate", "review"}
CURATION_FIELDS = {"status", "aliases", "notes", "duplicate_of"}
REQUIRED = {
    "id",
    "name",
    "package_name",
    "version",
    "version_present",
    "categories",
    "categories_original",
    "kind",
    "install",
    "dependencies",
    "dependencies_original",
    "flags",
}
WARNING_FLAGS = ALLOWED_FLAGS


def validate(data):
    errors = []
    warnings = []

    if not isinstance(data, dict):
        return ["top-level JSON must be an object"], []

    for key, entry in data.items():
        where = f"[{key}]"
        if not isinstance(entry, dict):
            errors.append(f"{where} entry is not an object")
            continue

        missing = sorted(REQUIRED - set(entry))
        if missing:
            errors.append(f"{where} missing fields: {', '.join(missing)}")

        if entry.get("id") != key:
            errors.append(f"{where} id mismatch: {entry.get('id')!r}")

        if not isinstance(entry.get("name"), str) or not entry["name"]:
            errors.append(f"{where} name must be a non-empty string")
        if not isinstance(entry.get("package_name"), str) or not entry["package_name"]:
            errors.append(f"{where} package_name must be a non-empty string")
        if not isinstance(entry.get("version_present"), bool):
            errors.append(f"{where} version_present must be bool")

        cats = entry.get("categories")
        if not isinstance(cats, list) or not all(isinstance(c, str) for c in cats):
            errors.append(f"{where} categories must be a list of strings")
        else:
            unknown = sorted(set(cats) - ALLOWED_CATEGORIES)
            if unknown:
                errors.append(f"{where} unknown categories: {', '.join(unknown)}")
            if not cats:
                errors.append(f"{where} categories must not be empty")

        kind = entry.get("kind")
        if kind not in ALLOWED_KINDS:
            errors.append(f"{where} invalid kind: {kind!r}")

        install = entry.get("install")
        if not isinstance(install, dict):
            errors.append(f"{where} install must be an object")
        else:
            install_type = install.get("type")
            if install_type not in ALLOWED_INSTALL_TYPES:
                errors.append(f"{where} invalid install.type: {install_type!r}")
            if install_type == "git" and not isinstance(install.get("url"), str):
                errors.append(f"{where} git install requires a URL string")
            if install_type == "system" and install.get("url") is not None:
                errors.append(f"{where} system install should not have a URL")

        deps = entry.get("dependencies")
        if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
            errors.append(f"{where} dependencies must be a list of strings")
        elif any(not d.strip() for d in deps):
            errors.append(f"{where} dependencies contains empty string")

        orig_deps = entry.get("dependencies_original")
        if orig_deps is not None and not isinstance(orig_deps, list):
            errors.append(f"{where} dependencies_original must be a list or null")

        flags = entry.get("flags")
        if not isinstance(flags, list) or not all(isinstance(f, str) for f in flags):
            errors.append(f"{where} flags must be a list of strings")
        else:
            unknown_flags = sorted(set(flags) - ALLOWED_FLAGS)
            if unknown_flags:
                errors.append(f"{where} unknown flags: {', '.join(unknown_flags)}")
            for flag in flags:
                if flag in WARNING_FLAGS:
                    warnings.append(f"{where} flagged: {flag}")

        orig_cats = entry.get("categories_original")
        if not isinstance(orig_cats, list):
            errors.append(f"{where} categories_original must be a list")

        # Optional curation fields (present in curated catalogs)
        if CURATION_FIELDS & set(entry):
            status = entry.get("status")
            if status not in ALLOWED_STATUS:
                errors.append(f"{where} invalid curation status: {status!r}")
            aliases = entry.get("aliases")
            if aliases is not None and (
                not isinstance(aliases, list)
                or not all(isinstance(a, str) for a in aliases)
            ):
                errors.append(f"{where} aliases must be a list of strings")
            if status == "duplicate" and not isinstance(entry.get("duplicate_of"), str):
                errors.append(
                    f"{where} duplicate entries require duplicate_of (canonical id)"
                )
            notes = entry.get("notes")
            if notes is not None and not isinstance(notes, str):
                errors.append(f"{where} notes must be a string")

        # Optional deep-curation fields
        repo_meta = entry.get("repo_meta")
        if repo_meta is not None and not isinstance(repo_meta, dict):
            errors.append(f"{where} repo_meta must be an object or null")
        version_source = entry.get("version_source")
        if version_source is not None and not isinstance(version_source, str):
            errors.append(f"{where} version_source must be a string or null")
        superseded_by = entry.get("superseded_by")
        if superseded_by is not None and not isinstance(superseded_by, str):
            errors.append(f"{where} superseded_by must be a string or null")

    return errors, warnings


def main():
    parser = argparse.ArgumentParser(
        description="Validate a normalized tools catalog JSON"
    )
    parser.add_argument(
        "--input",
        default="cybersf/data/tools_catalog.json",
        help="Path to normalized catalog",
    )
    parser.add_argument(
        "--show-warnings", action="store_true", help="Print informational warnings"
    )
    args = parser.parse_args()

    path = Path(args.input)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: could not read {path}: {exc}", file=sys.stderr)
        return 1

    errors, warnings = validate(data)
    if errors:
        print(f"Validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors[:100]:
            print(f"  {err}", file=sys.stderr)
        if len(errors) > 100:
            print(f"  ... and {len(errors) - 100} more", file=sys.stderr)
        return 1

    print(f"OK: {len(data)} entries validated")
    if args.show_warnings:
        print(f"Warnings ({len(warnings)}):")
        for warning in warnings:
            print(f"  {warning}")
    else:
        print(f"Warnings: {len(warnings)} (use --show-warnings to list)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
