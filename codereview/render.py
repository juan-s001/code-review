"""Renderers: JSON (canonical), Markdown, SARIF — all from the same findings.

Per Design: JSON is canonical; Markdown, SARIF and inline comments
are rendered from it, so all formats carry identical findings.
"""
from __future__ import annotations

import json

from .findings import SEVERITY_RANK
from .security import redact_secrets, sanitize_output

SARIF_LEVEL = {"Blocker": "error", "Major": "error", "Minor": "warning",
               "Nit": "note", "Question": "note", "Praise": "none"}


def report_to_dict(report: dict) -> dict:
    """Return the canonical report dict (keys sorted on dump)."""
    return report


def render_json(report: dict) -> str:
    """Canonical JSON: sorted keys, stable across runs."""
    return json.dumps(report, indent=2, sort_keys=True) + "\n"


def render_markdown(report: dict) -> str:
    """Markdown grouped by severity, then praise, then limits."""
    verdict = report.get("verdict", {})
    verdict_name = verdict.get("verdict") if isinstance(verdict, dict) else verdict
    lines = [f"# Code review — {verdict_name}", ""]
    intent = report.get("intent") or {}
    if isinstance(intent, dict):
        lines.append("## Intent")
        lines.append(intent.get("summary") or "(no intent supplied — see finding)")
        lines.append("")
    elif intent:
        lines.append("## Intent")
        lines.append(str(intent))
        lines.append("")
    if isinstance(verdict, dict) and verdict.get("trace"):
        lines.append("## Verdict trace")
        for step in verdict["trace"]:
            lines.append(f"- {sanitize_output(redact_secrets(str(step)))}")
        lines.append("")
    findings = report.get("findings", [])
    praise = [f for f in findings if f.get("severity") == "Praise"]
    others = [f for f in findings if f.get("severity") != "Praise"]
    others.sort(key=lambda f: SEVERITY_RANK.get(f.get("severity"), 3))
    lines.append("## Findings")
    lines.append(f"_{len(findings)} finding(s)_")
    lines.append("")
    for sev in ("Blocker", "Major", "Minor", "Nit", "Question"):
        group = [f for f in others if f.get("severity") == sev]
        if not group:
            continue
        lines.append(f"### {sev}")
        lines.append("")
        for f in group:
            locs = f.get("location") or []
            loc = ""
            if locs:
                first = locs[0]
                loc = first.get("file", "")
                if first.get("start") is not None:
                    loc += f":{first['start']}"
                    if first.get("end") and first["end"] != first["start"]:
                        loc += f"-{first['end']}"
                if len(locs) > 1:
                    loc += f" (+{len(locs) - 1} more)"
            label = f.get("label", "issue")
            deco = ", ".join(f.get("decoration") or [])
            lines.append(f"- **{label} ({deco})** `{sanitize_output(redact_secrets(loc))}` — "
                         f"{sanitize_output(redact_secrets(f.get('explanation', '')))}")
            if f.get("evidence"):
                lines.append(f"  - Evidence: `{sanitize_output(redact_secrets(f['evidence']))}`")
            if f.get("suggestion"):
                lines.append(f"  - Suggestion: {sanitize_output(redact_secrets(f['suggestion']))}")
            if f.get("rule"):
                lines.append(f"  - Rule: `{f['rule']}` · confidence: {f.get('confidence', '')}")
        lines.append("")
    if praise:
        lines.append("## Praise")
        for f in praise:
            lines.append(f"- {sanitize_output(redact_secrets(f.get('explanation', '')))}")
        lines.append("")
    dims = report.get("dimension_status") or {}
    if dims:
        lines.append("## Dimensions")
        for dim in sorted(dims):
            status = dims[dim]
            if isinstance(status, dict):
                lines.append(f"- {dim}: {status.get('status', '')}"
                             + (f" — {status['reason']}" if status.get("reason") else ""))
            else:
                lines.append(f"- {dim}: {status}")
        lines.append("")
    not_reviewed = report.get("not_reviewed") or []
    lines.append("## Not reviewed")
    if not_reviewed:
        for item in not_reviewed:
            lines.append(f"- {sanitize_output(redact_secrets(str(item)))}")
    else:
        lines.append("- Nothing skipped.")
    lines.append("")
    versions = report.get("versions") or {}
    if versions:
        lines.append("## Versions")
        for k in sorted(versions):
            lines.append(f"- {k}: {versions[k]}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_sarif(report: dict) -> str:
    """SARIF 2.1.0: Blocker/Major -> error, Minor -> warning,
    Nit/Question -> note, Praise -> none (still listed as a result)."""
    findings = report.get("findings", [])
    rules = []
    seen_rules: set[str] = set()
    results = []
    for f in findings:
        rule_id = f.get("rule") or f.get("id") or "core.review"
        if rule_id not in seen_rules:
            seen_rules.add(rule_id)
            rules.append({
                "id": rule_id,
                "name": rule_id,
                "shortDescription": {"text": f.get("explanation", "")[:200]},
                "defaultConfiguration": {"level": SARIF_LEVEL.get(f.get("severity"), "note")},
            })
        locs = f.get("location") or [{}]
        first = locs[0] if locs else {}
        region = {}
        if first.get("start") is not None:
            region["startLine"] = first["start"]
            if first.get("end"):
                region["endLine"] = first["end"]
        results.append({
            "ruleId": rule_id,
            "level": SARIF_LEVEL.get(f.get("severity"), "note"),
            "message": {"text": redact_secrets(f.get("explanation", ""))},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": first.get("file", "")},
                    **({"region": region} if region else {}),
                }
            }],
        })
    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "codereview",
                    "version": str((report.get("versions") or {}).get("codereview", "1.0.0")),
                    "informationUri": "https://example.invalid/codereview",
                    "rules": rules,
                }
            },
            "results": results,
        }],
    }
    return json.dumps(sarif, indent=2, sort_keys=True) + "\n"
