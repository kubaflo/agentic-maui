#!/usr/bin/env python3
"""Monthly merged and opened PR counts for dotnet/maui (UTC, GitHub search issueCount)."""
import argparse, calendar, datetime as dt, json, os, subprocess
from pathlib import Path


def months(first, last):
    y, m = first
    while (y, m) <= last:
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first-month", default="2024-01")
    parser.add_argument("--last-month", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    first = tuple(int(p) for p in args.first_month.split("-"))
    last = tuple(int(p) for p in args.last_month.split("-"))
    rows, aliases = [], []
    for i, (y, m) in enumerate(months(first, last)):
        span = f"{y}-{m:02d}-01..{y}-{m:02d}-{calendar.monthrange(y, m)[1]:02d}"
        rows.append({"month": f"{y}-{m:02d}", "range": span})
        aliases.append(f'm{i}:search(query:"repo:dotnet/maui is:pr is:merged merged:{span}", type:ISSUE, first:0){{issueCount}}')
        aliases.append(f'b{i}:search(query:"repo:dotnet/maui is:pr is:merged base:main merged:{span}", type:ISSUE, first:0){{issueCount}}')
        aliases.append(f'o{i}:search(query:"repo:dotnet/maui is:pr created:{span}", type:ISSUE, first:0){{issueCount}}')
    env = {k: v for k, v in os.environ.items() if k not in {"GH_TOKEN", "GITHUB_TOKEN"}}
    data = {}
    for start in range(0, len(aliases), 21):
        out = subprocess.run(["gh", "api", "graphql", "-f", "query={" + " ".join(aliases[start:start + 21]) + "}"],
                             env=env, capture_output=True, text=True, check=True)
        data.update(json.loads(out.stdout)["data"])
    for i, row in enumerate(rows):
        row["merged_prs"] = data[f"m{i}"]["issueCount"]
        row["merged_prs_base_main"] = data[f"b{i}"]["issueCount"]
        row["merged_prs_other_bases"] = row["merged_prs"] - row["merged_prs_base_main"]
        row["opened_prs"] = data[f"o{i}"]["issueCount"]
    snapshot = {
        "repository": "dotnet/maui",
        "collected_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "monthly": rows,
        "methodology": ["UTC calendar-month GitHub search counts across all branches; merged by merge date, opened by creation date. All PR types (community, team, bots).", "merged_prs counts every target branch (main, net11, inflight/*, candidate/*, release/*); merged_prs_base_main is the base:main subset."],
    }
    args.output.write_text(json.dumps(snapshot, indent=2) + "\n")
    for row in rows:
        print(row["month"], row["merged_prs"], row["merged_prs_base_main"], row["opened_prs"])


if __name__ == "__main__":
    main()
