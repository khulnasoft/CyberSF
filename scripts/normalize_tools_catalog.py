#!/usr/bin/env python3
"""Normalize and validate a raw tools catalog JSON.

Usage:
  python scripts/normalize_tools_catalog.py \
      --input /path/to/raw.json \
      --output cybersf/data/tools_catalog.json \
      --report cybersf/data/tools_catalog.report.json

If --input is omitted, the script expects a raw catalog at /tmp/opencode/tools_catalog.json.
"""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

CATEGORY_MAP = {
    "information_gathering": "information_gathering",
    "information gathering": "information_gathering",
    "ip_tracking": "information_gathering",
    "ip-tracking tools": "information_gathering",
    "network_scanning": "network_scanning",
    "vulnerability_scanner": "vulnerability_scanning",
    "vulnerability scanner": "vulnerability_scanning",
    "scanner": "vulnerability_scanning",
    "scanning": "vulnerability_scanning",
    "web_hacking": "web_application",
    "web hacking": "web_application",
    "web_application_security": "web_application",
    "exploitation_tools": "exploitation",
    "exploitation tools": "exploitation",
    "password_attack": "password_attacks",
    "password attacks": "password_attacks",
    "wireless_testing": "wireless",
    "wireless testing": "wireless",
    "sniffing_spoofing": "sniffing_spoofing",
    "sniffing & spoofing": "sniffing_spoofing",
    "sniffing_and_spoofing": "sniffing_spoofing",
    "forensics_tools": "forensics",
    "forensics tools": "forensics",
    "maintaining_access": "maintaining_access",
    "maintaining access": "maintaining_access",
    "post_exploitation": "post_exploitation",
    "remote_access": "remote_access",
    "ddos": "stress_testing_ddos",
    "stress_testing": "stress_testing_ddos",
    "ddos_stress_testing": "stress_testing_ddos",
    "social_engineering": "social_engineering",
    "mobile_security": "mobile_security",
    "privacy_anonymization": "privacy_anonymization",
    "termux_os": "platform_termux",
    "termux os": "platform_termux",
    "package": "system_package",
    "web_server": "system_package",
    "programming_language": "runtime",
    "security": "misc_security",
}

DEP_MAP = {
    "gpp": "g++",
    "golang": "go",  # normalize name; original preserved in dependencies_original
}

ABUSE_REVIEW_IDS = {"spammer-email", "spammer-grab", "email-spammer", "litespam"}


def norm_url(url):
    if url is None:
        return None
    url = str(url).strip()
    return url or None


def norm_deps(deps):
    if deps is None:
        return []
    out = []
    for dep in deps:
        if dep is None:
            continue
        dep = str(dep).strip()
        if not dep:
            continue
        dep = DEP_MAP.get(dep, dep)
        if dep not in out:
            out.append(dep)
    return out


def norm_categories(cats):
    original = list(cats or [])
    canonical = []
    unmapped = []
    for cat in original:
        key = str(cat).strip().lower()
        mapped = CATEGORY_MAP.get(key)
        if mapped is None:
            unmapped.append(cat)
            mapped = key.replace(" ", "_")
        if mapped not in canonical:
            canonical.append(mapped)
    return original, canonical, unmapped


def infer_install_type(entry):
    pm = entry.get("package_manager")
    if pm == "git":
        return "git"
    if pm == "curl":
        return "curl"
    if pm == "package_manager":
        return "system"
    return pm or "unknown"


def infer_kind(entry, canonical_categories, install_type):
    if "runtime" in canonical_categories:
        return "runtime"
    if "system_package" in canonical_categories and install_type == "system":
        return "system_package"
    if "platform_termux" in canonical_categories and install_type != "git":
        return "platform_bootstrap"
    return "tool"


def normalize(data):
    normalized = {}
    issues = collections.Counter()
    unmapped_categories = collections.Counter()
    duplicate_urls = collections.defaultdict(list)

    for key, value in data.items():
        original_cats, canonical_cats, unmapped = norm_categories(value.get("category"))
        for item in unmapped:
            unmapped_categories[item] += 1

        url = norm_url(value.get("url"))
        deps = norm_deps(value.get("dependency"))
        install_type = infer_install_type(value)
        kind = infer_kind(value, canonical_cats, install_type)

        if value.get("dependency") is None or any(
            d is None for d in (value.get("dependency") or [])
        ):
            issues["null_dependency"] += 1
        if "version" not in value:
            issues["missing_version"] += 1
        if value.get("package_manager") == "package_manager":
            issues["placeholder_package_manager"] += 1
        if url:
            norm = url.rstrip("/").lower()
            if norm.endswith(".git"):
                norm = norm[:-4]
            duplicate_urls[norm].append(key)

        flags = []
        if "version" not in value:
            flags.append("missing_version")
        if value.get("package_manager") == "package_manager":
            flags.append("placeholder_package_manager")
        if url is None:
            flags.append("missing_url")
        if install_type == "curl":
            flags.append("curl_install_review")
        if "misc_security" in canonical_cats:
            flags.append("ambiguous_category")
        if key.lower() in ABUSE_REVIEW_IDS:
            flags.append("abuse_risk_review")

        normalized[key] = {
            "id": key,
            "name": value.get("name"),
            "package_name": value.get("package_name"),
            "version": value.get("version"),
            "version_present": "version" in value,
            "categories": canonical_cats,
            "categories_original": original_cats,
            "kind": kind,
            "install": {
                "type": install_type,
                "package_manager_raw": value.get("package_manager"),
                "url": url,
            },
            "dependencies": deps,
            "dependencies_original": value.get("dependency"),
            "flags": flags,
        }

    dup_url_groups = {u: ks for u, ks in duplicate_urls.items() if len(ks) > 1}
    by_pkg = collections.defaultdict(list)
    for key, value in normalized.items():
        by_pkg[(value["package_name"] or "").lower()].append(key)
    dup_pkg_groups = {p: ks for p, ks in by_pkg.items() if len(ks) > 1}

    cat_counts = collections.Counter()
    for value in normalized.values():
        for cat in value["categories"]:
            cat_counts[cat] += 1
    kind_counts = collections.Counter(v["kind"] for v in normalized.values())
    install_counts = collections.Counter(
        v["install"]["type"] for v in normalized.values()
    )
    flag_counts = collections.Counter(
        flag for v in normalized.values() for flag in v["flags"]
    )

    report = {
        "total": len(normalized),
        "missing_version_count": issues.get("missing_version", 0),
        "placeholder_package_manager_count": issues.get(
            "placeholder_package_manager", 0
        ),
        "null_dependency_count": issues.get("null_dependency", 0),
        "kind_counts": dict(kind_counts),
        "install_type_counts": dict(install_counts),
        "canonical_category_counts": dict(cat_counts.most_common()),
        "flag_counts": dict(flag_counts.most_common()),
        "duplicate_url_groups": dup_url_groups,
        "duplicate_package_name_groups": dup_pkg_groups,
        "unmapped_categories": dict(unmapped_categories),
        "curl_install_entries": [
            k for k, v in normalized.items() if v["install"]["type"] == "curl"
        ],
        "placeholder_entries": [
            k
            for k, v in normalized.items()
            if v["flags"] and "placeholder_package_manager" in v["flags"]
        ],
        "notes": [
            "Categories are normalized via an explicit alias map; originals preserved in categories_original.",
            "Dependencies are deduped and nulls removed; originals preserved in dependencies_original.",
            "System/runtime/placeholder entries should not be treated as GitHubRepo-installable tools.",
        ],
    }
    return normalized, report


def main():
    parser = argparse.ArgumentParser(
        description="Normalize a raw cybersf tool catalog JSON"
    )
    parser.add_argument(
        "--input",
        default="/tmp/opencode/tools_catalog.json",
        help="Path to raw catalog JSON",
    )
    parser.add_argument(
        "--output",
        default="cybersf/data/tools_catalog.json",
        help="Path to write normalized catalog",
    )
    parser.add_argument(
        "--report",
        default="cybersf/data/tools_catalog.report.json",
        help="Path to write report JSON",
    )
    args = parser.parse_args()

    src = Path(args.input)
    out = Path(args.output)
    report_path = Path(args.report)

    data = json.loads(src.read_text(encoding="utf-8"))
    normalized, report = normalize(data)

    out.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(normalized, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print(f"Wrote {out}")
    print(f"Wrote {report_path}")
    print(f"Total: {report['total']}")
    print(f"Kinds: {report['kind_counts']}")
    print(f"Install types: {report['install_type_counts']}")
    print(f"Flags: {report['flag_counts']}")
    if report["unmapped_categories"]:
        print(f"Unmapped categories: {report['unmapped_categories']}")


if __name__ == "__main__":
    main()
