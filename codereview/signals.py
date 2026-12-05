"""Ingest automation signals (CI / linter / scanner JSON or SARIF).

FR-4: ingest linter, test and scanner output; never duplicate a
linter finding as a review finding. Failing checks are summarized
once; style points tools already enforce are skipped.
"""
from __future__ import annotations

import json
import os


def _load_json_file(path: str) -> dict | list:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _sarif_checks(data: dict) -> list[dict]:
    checks: list[dict] = []
    for run in data.get("runs", []) or []:
        for result in run.get("results", []) or []:
            locs = result.get("locations", []) or []
            file = ""
            line = None
            if locs:
                phys = locs[0].get("physicalLocation", {}) or {}
                file = (phys.get("artifactLocation") or {}).get("uri", "")
                region = phys.get("region") or {}
                line = region.get("startLine")
            checks.append({
                "rule": result.get("ruleId", ""),
                "level": result.get("level", ""),
                "message": (result.get("message") or {}).get("text", ""),
                "file": file,
                "line": line,
                "source": "sarif",
            })
    return checks


def _generic_checks(data) -> list[dict]:
    """Best-effort extraction from linter JSON shapes (ruff, eslint, bandit...)."""
    checks: list[dict] = []
    items = data if isinstance(data, list) else data.get("results") or data.get("issues") or []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        checks.append({
            "rule": str(item.get("rule_id") or item.get("ruleId") or item.get("code") or item.get("test_id") or ""),
            "level": str(item.get("level") or item.get("severity") or ""),
            "message": str(item.get("message") or item.get("msg") or item.get("text") or ""),
            "file": str(item.get("filename") or item.get("file") or item.get("path") or ""),
            "line": item.get("line") or item.get("line_number"),
            "source": "linter",
        })
    return checks


def ingest_signals(path: str) -> dict:
    """Load a signals file. Returns {"summary": [...], "checks": [...],
    "linter_keys": {(rule, file, line), ...}}.

    ``summary`` has one line per failing check (deduplicated by
    rule+file+line). Raises FileNotFoundError / ValueError on bad input.
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"No such signals file: {path}")
    data = _load_json_file(path)
    if isinstance(data, dict) and data.get("$schema") and "sarif" in str(data.get("$schema")):
        checks = _sarif_checks(data)
    elif isinstance(data, dict) and "runs" in data:
        checks = _sarif_checks(data)
    else:
        checks = _generic_checks(data)
    seen: set[tuple] = set()
    summary: list[str] = []
    keys: set[tuple] = set()
    for c in checks:
        key = (c["rule"], c["file"], c["line"])
        keys.add(key)
        if key in seen:
            continue
        seen.add(key)
        loc = c["file"] + (f":{c['line']}" if c["line"] else "")
        summary.append(f"{c['rule'] or 'check'} {loc} — {c['message']}".strip())
    return {"summary": summary, "checks": checks, "linter_keys": keys}


def summarize_signals(signals: dict) -> list[str]:
    """One summary line per failing check (already deduplicated)."""
    return list(signals.get("summary", []))


def filter_linter_duplicates(findings, signals: dict):
    """Drop review findings that restate a failing linter/scanner check.

    A finding is a duplicate when its rule matches a signal rule and
    its first location matches the signal's file (and line, when both
    are known). Returns (kept, dropped_count).
    """
    keys = signals.get("linter_keys") or set()
    if not keys:
        return list(findings), 0
    by_rule: dict[str, set] = {}
    for rule, file, line in keys:
        by_rule.setdefault(rule, set()).add((file, line))
    kept = []
    dropped = 0
    for f in findings:
        rule = f.rule if hasattr(f, "rule") else f.get("rule", "")
        locs = f.location if hasattr(f, "location") else f.get("location", [])
        first = locs[0] if locs else {}
        file = first.get("file", "")
        line = first.get("start")
        dup = False
        if rule and rule in by_rule:
            for sfile, sline in by_rule[rule]:
                if sfile == file and (sline is None or line is None or sline == line):
                    dup = True
                    break
        if dup:
            dropped += 1
        else:
            kept.append(f)
    return kept, dropped
