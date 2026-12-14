#!/usr/bin/env python3
"""Deep-curation pass: apply verified GitHub metadata to the curated catalog.

Inputs:
  --input   curated catalog JSON (default cybersf/data/tools_catalog.curated.json)
  --meta    verified GitHub metadata JSON (default cybersf/data/github_repo_metadata.json)
Outputs:
  --output  deep-curated catalog JSON (default cybersf/data/tools_catalog.deep.json)
  --report  summary report JSON (default cybersf/data/tools_catalog.deep.report.json)

Metadata is matched against install.url (normalized by stripping scheme, host and .git).
"""

from __future__ import annotations

import argparse
import collections
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

# id -> canonical replacement established by upstream description/history
SUPERSEDED_BY = {
    "wifite": "wifite2",
    "netattack": "netattack2",
}

NEW_FLAGS = {"verified_repo", "version_verified", "stale", "superseded"}


def normalize_repo_key(url: str) -> str:
    """Convert a GitHub URL into owner/repo without scheme or .git suffix."""
    value = str(url or "").strip().rstrip("/")
    for prefix in (
        "https://github.com/",
        "http://github.com/",
        "git@github.com:",
        "https://gitlab.com/",
    ):
        if value.startswith(prefix):
            value = value[len(prefix) :]
            break
    if value.endswith(".git"):
        value = value[:-4]
    return value.lower()


def days_since(timestamp: str, now: datetime) -> int:
    """Return whole days between an ISO-8601 timestamp and now."""
    pushed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    return (now - pushed).days


def deep_curate(
    catalog: Dict[str, dict], meta: Dict[str, dict], now: datetime
) -> tuple:
    meta_index = {
        normalize_repo_key(key): value
        for key, value in meta.items()
        if not key.startswith("_")
    }
    stale_after = int(meta.get("_meta", {}).get("stale_after_days", 1095))
    result = json.loads(json.dumps(catalog))  # deep copy

    matched = []
    versions_filled = []
    stale_ids = []
    superseded_ids = []

    for tool_id, entry in result.items():
        url = (entry.get("install") or {}).get("url") or ""
        repo_key = normalize_repo_key(url)
        repo_meta = meta_index.get(repo_key)
        flags = list(entry.get("flags") or [])

        if repo_meta:
            matched.append(tool_id)
            entry["repo_meta"] = {
                "full_name": repo_meta.get("full_name"),
                "license": repo_meta.get("license"),
                "archived": repo_meta.get("archived"),
                "pushed_at": repo_meta.get("pushed_at"),
                "stargazers_count": repo_meta.get("stargazers_count"),
                "description": repo_meta.get("description"),
            }
            if "verified_repo" not in flags:
                flags.append("verified_repo")

            latest = repo_meta.get("latest_release")
            if latest and not entry.get("version"):
                entry["version"] = latest
                entry["version_present"] = True
                entry["version_source"] = "github_release"
                versions_filled.append(tool_id)
                if "version_verified" not in flags:
                    flags.append("version_verified")
                if "missing_version" in flags:
                    flags.remove("missing_version")

            pushed_at = repo_meta.get("pushed_at")
            if pushed_at and days_since(pushed_at, now) > stale_after:
                stale_ids.append(tool_id)
                if "stale" not in flags:
                    flags.append("stale")

        canonical = SUPERSEDED_BY.get(tool_id)
        if canonical and canonical in result:
            entry["superseded_by"] = canonical
            if entry.get("status") == "active":
                entry["status"] = "review"
            note = f"Superseded by {canonical}."
            current_notes = entry.get("notes") or ""
            if note not in current_notes:
                entry["notes"] = (current_notes + " " + note).strip()
            superseded_ids.append(tool_id)
            if "superseded" not in flags:
                flags.append("superseded")

        entry["flags"] = flags

    status_counts = collections.Counter(e.get("status") for e in result.values())
    flag_counts = collections.Counter(
        f for e in result.values() for f in e.get("flags", [])
    )
    report = {
        "total": len(result),
        "verified_repo_count": len(matched),
        "matched_ids": matched,
        "versions_filled": {
            tool_id: result[tool_id]["version"] for tool_id in versions_filled
        },
        "stale_ids": stale_ids,
        "superseded_ids": superseded_ids,
        "status_counts": dict(status_counts),
        "flag_counts": dict(flag_counts.most_common()),
        "verified_at": meta.get("_meta", {}).get("verified_at"),
        "stale_after_days": stale_after,
        "notes": [
            "Metadata covers only the targeted repos in github_repo_metadata.json.",
            "version values filled from GitHub latest release are marked version_source=github_release.",
            "stale means last push older than stale_after_days as of verified_at.",
        ],
    }
    return result, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Deep-curate the tools catalog")
    parser.add_argument("--input", default="cybersf/data/tools_catalog.curated.json")
    parser.add_argument("--meta", default="cybersf/data/github_repo_metadata.json")
    parser.add_argument("--output", default="cybersf/data/tools_catalog.deep.json")
    parser.add_argument(
        "--report", default="cybersf/data/tools_catalog.deep.report.json"
    )
    args = parser.parse_args()

    catalog = json.loads(Path(args.input).read_text(encoding="utf-8"))
    meta = json.loads(Path(args.meta).read_text(encoding="utf-8"))
    verified_at = datetime.fromisoformat(meta["_meta"]["verified_at"]).replace(
        tzinfo=timezone.utc
    )
    result, report = deep_curate(catalog, meta, verified_at)

    out = Path(args.output)
    rp = Path(args.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    rp.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    rp.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print(f"Wrote {out}")
    print(f"Wrote {rp}")
    print(f"Verified repos: {report['verified_repo_count']}")
    print(f"Versions filled: {report['versions_filled']}")
    print(f"Stale: {report['stale_ids']}")
    print(f"Superseded: {report['superseded_ids']}")
    print(f"Status counts: {report['status_counts']}")


if __name__ == "__main__":
    main()
