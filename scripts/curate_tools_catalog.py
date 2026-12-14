#!/usr/bin/env python3
"""Apply an explicit curation layer to the normalized tools catalog.

Adds per-entry fields:
  status: active | excluded | duplicate | review
  aliases: list of alternate ids
  duplicate_of: canonical id when status == duplicate
  notes: short reason for excluded/review/duplicate

Curation rules are data-driven from CURATION below so they are easy to audit/edit.
Output: cybersf/data/tools_catalog.curated.json + cybersf/data/tools_catalog.curated.report.json
"""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

# id -> rule. Rule values: reason string (excluded/review), or {"duplicate_of": id, ...}
CURATION = {
    # exact duplicate repo (same URL + package_name). Keep the descriptive id.
    "SET": {
        "status": "duplicate",
        "duplicate_of": "social-engineer-toolkit",
        "notes": "Same repository as social-engineer-toolkit; use canonical id.",
    },
    # abuse / spam tooling - do not surface in the framework accelerator.
    "Email-Spammer": {
        "status": "excluded",
        "notes": "Bulk email spam/abuse tooling; excluded from curated catalog.",
    },
    "Spammer-Email": {
        "status": "excluded",
        "notes": "Bulk email spam/abuse tooling; excluded from curated catalog.",
    },
    "Spammer-Grab": {
        "status": "excluded",
        "notes": "Bulk email/spam scraping tooling; excluded from curated catalog.",
    },
    "LITESPAM": {
        "status": "excluded",
        "notes": "Bulk SMS/email spam tooling; excluded from curated catalog.",
    },
    # ambiguous catch-all category - keep but flag for human review.
    "Umbrella": {"status": "review", "notes": "Category 'security' is ambiguous."},
    "Vegile": {"status": "review", "notes": "Category 'security' is ambiguous."},
    "WP-plugin-scanner": {
        "status": "review",
        "notes": "Category 'Security' is ambiguous.",
    },
    "WebScarab": {"status": "review", "notes": "Category 'Security' is ambiguous."},
    "WhatWeb": {"status": "review", "notes": "Category 'Security' is ambiguous."},
    "WiFi-Pumpkin": {"status": "review", "notes": "Category 'Security' is ambiguous."},
    "WifiBruteCrack": {
        "status": "review",
        "notes": "Category 'Security' is ambiguous.",
    },
    "XPL-SEARCH": {"status": "review", "notes": "Category 'Security' is ambiguous."},
    "admin-panel-finder": {
        "status": "review",
        "notes": "Category 'Security' is ambiguous.",
    },
    "airgeddon": {"status": "review", "notes": "Category 'Security' is ambiguous."},
    # curl/bootstrap installs need explicit trust review before runtime integration.
    "arch-linux": {
        "status": "review",
        "notes": "curl-installed bootstrap script; review before use.",
    },
    "metasploit-framework": {
        "status": "review",
        "notes": "curl-installed installer wrapper; review before use.",
    },
}


def curate(data):
    curated = json.loads(json.dumps(data))  # deep copy
    # ensure canonical target gets the duplicate's id as an alias
    for tool_id, rule in CURATION.items():
        if tool_id not in curated:
            continue
        status = rule.get("status", "review")
        entry = curated[tool_id]
        entry["status"] = status
        entry.setdefault("aliases", [])
        entry["notes"] = rule.get("notes", "")
        if status == "duplicate" and rule.get("duplicate_of"):
            target = rule["duplicate_of"]
            entry["duplicate_of"] = target
            if target in curated:
                curated[target].setdefault("aliases", [])
                if tool_id not in curated[target]["aliases"]:
                    curated[target]["aliases"].append(tool_id)

    for tool_id, entry in curated.items():
        if "status" not in entry:
            entry["status"] = "active"
            entry.setdefault("aliases", [])
            entry.setdefault("notes", "")

    status_counts = collections.Counter(e["status"] for e in curated.values())
    active_by_category = collections.Counter()
    for e in curated.values():
        if e["status"] == "active":
            for cat in e["categories"]:
                active_by_category[cat] += 1

    report = {
        "total": len(curated),
        "status_counts": dict(status_counts),
        "active_by_category": dict(active_by_category.most_common()),
        "excluded_ids": [k for k, v in curated.items() if v["status"] == "excluded"],
        "duplicate_ids": [k for k, v in curated.items() if v["status"] == "duplicate"],
        "review_ids": [k for k, v in curated.items() if v["status"] == "review"],
        "notes": [
            "status=duplicate entries are retained for traceability but should be skipped by consumers.",
            "status=excluded entries are high-risk/abuse tooling; do not surface in the framework.",
            "status=review entries need a human decision before integration.",
        ],
    }
    return curated, report


def main():
    parser = argparse.ArgumentParser(description="Curate the normalized tools catalog")
    parser.add_argument("--input", default="cybersf/data/tools_catalog.json")
    parser.add_argument("--output", default="cybersf/data/tools_catalog.curated.json")
    parser.add_argument(
        "--report", default="cybersf/data/tools_catalog.curated.report.json"
    )
    args = parser.parse_args()

    src = Path(args.input)
    data = json.loads(src.read_text(encoding="utf-8"))
    curated, report = curate(data)

    out = Path(args.output)
    rp = Path(args.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    rp.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(curated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    rp.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print(f"Wrote {out}")
    print(f"Wrote {rp}")
    print(f"Status counts: {report['status_counts']}")
    print(f"Excluded: {report['excluded_ids']}")
    print(f"Duplicates: {report['duplicate_ids']}")
    print(f"Review count: {len(report['review_ids'])}")


if __name__ == "__main__":
    main()
