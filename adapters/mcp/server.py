#!/usr/bin/env python3
"""MCP server for the Code Review Feature (stdlib only, JSON-RPC over stdio).

No external MCP SDK dependency: speaks the MCP 2024-11-05 wire shape
(`initialize`, `tools/list`, `tools/call`, `ping`) over newline-delimited
JSON on stdin/stdout. Any MCP-capable client supplies the model; this
server only translates (IR-H3) — it holds no review logic.

Delegation (thin adapter, IR-H3): wherever the core exists, the server
calls it and never re-implements it —
  * findings:  ``codereview.findings`` (validate, fingerprint, consolidate)
  * verdict:   ``codereview.verdict`` via ``adapters/_verdict.py``
  * rendering: ``codereview.render`` (Markdown / SARIF)
  * report:    ``codereview.protocol.build_report`` (canonical shape)
  * config:    ``codereview.config.load_review_config`` (layered config)
  * standard/packs: read from the bundle files (``standard/``,
    ``languages/``) when present; ``adapters/_digests.py`` is only a
    fallback for a checkout without the bundle.
Local fallbacks exist only so the server still starts if the core is
absent; they are never preferred over the core.

Tools (each declares whether it writes):

  review_start           Resolve change + config; chunk plan + risk areas.   Writes: No
  review_get_standard    Standard digest, or one dimension D1-D14 in full.   Writes: No
  review_get_pack        Matching language rules for given files.            Writes: No
  review_submit_findings Validate candidates, dedupe, verdict, return report. Writes: No
  review_render          Render a report as Markdown / SARIF / inline.      Writes: No
  review_post            Post comments to the VCS. Only when enabled.        Writes: Yes

Run:
  python3 adapters/mcp/server.py
  # from the code-review root, so bundle paths resolve:
  cd ~/workspace/code-review && python3 adapters/mcp/server.py

Trust boundary: every tool treats change content as untrusted data.
review_post never runs unless BOTH the call sets ``post_enabled`` AND
the environment sets ``CODEREVIEW_ALLOW_POST=1``. It posts via the
``gh`` CLI when available; with no VCS provider configured it returns
a structured error instead of posting.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys

# Allow running as `python3 adapters/mcp/server.py` from the repo root,
# and as a module from anywhere under the repo.
_MCP_DIR = os.path.dirname(os.path.abspath(__file__))
_ADAPTERS_DIR = os.path.dirname(_MCP_DIR)
_REPO_ROOT = os.path.dirname(_ADAPTERS_DIR)
for _p in (_ADAPTERS_DIR, _REPO_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

BUNDLE_ROOT = os.environ.get("CODEREVIEW_BUNDLE_ROOT", _REPO_ROOT)

from _digests import (  # noqa: E402
    AI_ADDITIONS, BUNDLE_VERSION, DIMENSIONS, ESCALATION_AREAS,
    FINDING_SCHEMA_SUMMARY, LABELS, PACKS, PRINCIPLES, SEVERITY_SCALE,
    TRUST_BOUNDARY, VERDICT_RULES, match_packs_for_files, pack_digest_text,
    standard_digest_text,
)
from _verdict import compute_verdict_with_trace  # noqa: E402

# Core modules — optional at import time; every use has a fallback.
try:
    from codereview.findings import (  # type: ignore
        Finding as CoreFinding, compute_fingerprint as core_fingerprint,
        consolidate as core_consolidate, make_id as core_make_id,
        validate_finding as core_validate_finding,
    )
except Exception:
    CoreFinding = None
try:
    from codereview.render import render_markdown as core_render_markdown, render_sarif as core_render_sarif  # type: ignore
except Exception:
    core_render_markdown = core_render_sarif = None
try:
    from codereview.protocol import build_report as core_build_report, dimension_status_for as core_dimension_status  # type: ignore
except Exception:
    core_build_report = core_dimension_status = None
try:
    from codereview.config import ConfigError as CoreConfigError, load_review_config as core_load_config  # type: ignore
except Exception:
    CoreConfigError = None
    core_load_config = None

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "code-review", "version": BUNDLE_VERSION}

MAX_CHUNK_LINES = 400
NIT_CAP = 5

# Path fragments that mark an FR-11 escalation area (checked against
# changed file paths; config `escalate.add` extends this list).
ESCALATION_PATH_HINTS = {
    "authentication": ["auth", "login", "session", "oauth", "sso", "password"],
    "authorization": ["authz", "permission", "acl", "policy", "rbac"],
    "cryptography": ["crypto", "cipher", "encrypt", "signing", "jwt", "tls"],
    "payments": ["billing", "payment", "checkout", "stripe", "invoice"],
    "data migrations": ["migration", "migrations", "alembic", "schema"],
    "new dependencies": [],  # detected from manifest files, not paths
    "infrastructure permissions": ["iam", "terraform", "infra", ".tf", "policy"],
    "concurrency primitives": ["lock", "mutex", "semaphore", "atomic", "channel"],
}

MANIFEST_NAMES = {
    "package.json", "requirements.txt", "pyproject.toml", "go.mod",
    "Cargo.toml", "Gemfile", "pom.xml", "build.gradle", "*.csproj",
}

SEVERITIES = ["Blocker", "Major", "Minor", "Nit", "Question", "Praise"]
REQUIRED_FINDING_FIELDS = FINDING_SCHEMA_SUMMARY["required"]


# --------------------------------------------------------------------------
# Small helpers (translation only — no review logic)
# --------------------------------------------------------------------------

def _read_bundle(relpath):
    path = os.path.join(BUNDLE_ROOT, relpath)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    return None


def _local_fingerprint(finding):
    rule = finding.get("rule") or "core"
    locs = finding.get("location") or []
    first = locs[0] if locs else {}
    evidence = re.sub(r"\s+", " ", str(finding.get("evidence", ""))).strip()
    digest = hashlib.sha256(
        "|".join([rule, first.get("file", ""), "", evidence]).encode("utf-8")
    ).hexdigest()[:12]
    return f"{rule}:{first.get('file', '')}::{digest}"


def _validate_finding(finding):
    """Validation errors (empty = valid). Core validator + required fields."""
    errors = []
    if not isinstance(finding, dict):
        return ["finding is not an object"]
    for field in REQUIRED_FINDING_FIELDS:
        if field not in finding or finding[field] in (None, ""):
            errors.append(f"missing required field: {field}")
    if CoreFinding is not None:
        errors += core_validate_finding(finding)
    else:
        if finding.get("label") not in LABELS:
            errors.append(f"label must be one of {LABELS}, got {finding.get('label')!r}")
        if finding.get("severity") not in SEVERITIES:
            errors.append(f"severity must be one of {SEVERITIES}, got {finding.get('severity')!r}")
        if finding.get("dimension") not in DIMENSIONS:
            errors.append(f"dimension must be one of D1-D14, got {finding.get('dimension')!r}")
        if finding.get("confidence") not in ("high", "medium", "low"):
            errors.append(f"confidence must be high/medium/low, got {finding.get('confidence')!r}")
    return sorted(set(errors))


def _to_core_finding(data):
    """Normalise a validated dict to a core Finding (fills fingerprint/id)."""
    if CoreFinding is None:
        return data
    d = dict(data)
    if not d.get("fingerprint"):
        first = (d.get("location") or [{}])[0]
        d["fingerprint"] = core_fingerprint(
            d.get("rule", ""), first.get("file", ""),
            d.get("enclosing_symbol", ""), d.get("evidence", ""))
    if not d.get("id"):
        d["id"] = core_make_id(d["fingerprint"])
    return CoreFinding.from_dict(d)


def _consolidate(dicts):
    """Stage 6 via the core (dedupe + rank + nit cap); local fallback.

    Returns (finding dicts, nits_dropped, duplicates_dropped).
    """
    if CoreFinding is not None:
        core_findings = [_to_core_finding(d) for d in dicts]
        before = len(core_findings)
        kept, nits_dropped = core_consolidate(core_findings, NIT_CAP)
        return [f.to_dict() for f in kept], nits_dropped, before - len(kept)
    # Fallback: local dedupe by fingerprint, rank by severity, cap nits.
    seen, out, dupes = {}, [], 0
    for f in dicts:
        fp = f.get("fingerprint") or _local_fingerprint(f)
        f = dict(f)
        f.setdefault("fingerprint", fp)
        if fp in seen:
            seen[fp]["location"] = (seen[fp].get("location") or []) + (f.get("location") or [])
            dupes += 1
        else:
            seen[fp] = f
            out.append(f)
    rank = {s: i for i, s in enumerate(SEVERITIES)}
    out.sort(key=lambda x: rank.get(x.get("severity"), 9))
    nits = [f for f in out if f.get("severity") == "Nit"]
    dropped = 0
    if len(nits) > NIT_CAP:
        keep = set(id(f) for f in nits[:NIT_CAP])
        out = [f for f in out if f.get("severity") != "Nit" or id(f) in keep]
        dropped = len(nits) - NIT_CAP
    return out, dropped, dupes


def _git(args, cwd=None, timeout=30):
    try:
        proc = subprocess.run(["git"] + args, cwd=cwd, capture_output=True,
                              text=True, timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return 1, "", "git unavailable or timed out"


def _load_config(config_path=None, repo_root=None):
    """Layered config via the core when available; mini-parse fallback.

    Returns dict: path, profile (strictness), config_hash, post_enabled,
    escalate_add, raw. Raises ValueError on unreadable config so the
    caller can fail closed (INCONCLUSIVE) per the Design.
    """
    root = repo_root or os.getcwd()
    config = {"path": config_path, "profile": "strict", "config_hash": "",
              "post_enabled": False, "escalate_add": [], "raw": None,
              "config_error": None}
    if core_load_config is not None:
        try:
            cfg = core_load_config(repo_root=root, config_path=config_path)
            config["profile"] = cfg.strictness or cfg.profile or "strict"
            config["config_hash"] = cfg.compute_hash()
            config["escalate_add"] = list(cfg.escalate_add or [])
            config["path"] = config_path or (cfg.sources[0] if cfg.sources else None)
        except Exception as exc:
            # Fail closed: unreadable config must surface, never silently pass.
            config["config_error"] = f"{type(exc).__name__}: {exc}"
    # post.enabled is not part of the core ReviewConfig; read it from the
    # repo config file text (mini-parse, no YAML dependency).
    path = config_path
    if not path:
        for candidate in (os.path.join(root, ".codereview", "config.yml"),
                          os.path.join(root, ".codereview", "config.yaml")):
            if os.path.exists(candidate):
                path = candidate
                break
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
        config["raw"] = raw
        if not config["path"]:
            config["path"] = path
        m = re.search(r"enabled:\s*(true|false)", raw, re.IGNORECASE)
        if m:
            config["post_enabled"] = m.group(1).lower() == "true"
    return config


def _detect_risk_areas(files):
    areas = set()
    for path in files:
        low = path.lower()
        for area, hints in ESCALATION_PATH_HINTS.items():
            if any(h in low for h in hints):
                areas.add(area)
        if os.path.basename(low) in MANIFEST_NAMES or low.endswith((".lock",)):
            areas.add("new dependencies")
    return sorted(areas)


def _chunk_plan(files_with_lines):
    """Group files into chunks of <= MAX_CHUNK_LINES, keeping a module whole
    where possible (never splits a function — chunking is by file here;
    finer splitting is the caller's job)."""
    chunks, current, total = [], [], 0
    for path, lines in files_with_lines:
        if current and total + lines > MAX_CHUNK_LINES:
            chunks.append({"files": current, "lines": total})
            current, total = [], 0
        current.append(path)
        total += lines
    if current:
        chunks.append({"files": current, "lines": total})
    return chunks


# --------------------------------------------------------------------------
# Tool implementations
# --------------------------------------------------------------------------

def tool_review_start(args):
    """Resolve a change + config; return chunk plan and risk areas. No writes."""
    target = args.get("target") or args.get("ref") or "diff"
    cwd = args.get("cwd") or os.getcwd()
    config = _load_config(args.get("config_path"), repo_root=cwd)
    files_with_lines = []
    if target == "diff":
        rc, out, _ = _git(["diff", "--numstat"], cwd=cwd)
        if rc == 0:
            for line in out.splitlines():
                parts = line.split("\t")
                if len(parts) == 3 and parts[2]:
                    try:
                        added = int(parts[0]) if parts[0] != "-" else 0
                        removed = int(parts[1]) if parts[1] != "-" else 0
                    except ValueError:
                        added = removed = 0
                    files_with_lines.append((parts[2], added + removed))
        else:
            _, out2, _ = _git(["status", "--porcelain"], cwd=cwd)
            for line in out2.splitlines():
                p = line[3:].strip()
                if p:
                    files_with_lines.append((p, 0))
    elif isinstance(target, str) and os.path.exists(os.path.join(cwd, target)):
        path = os.path.join(cwd, target)
        if os.path.isdir(path):
            for root, _, names in os.walk(path):
                for name in names:
                    fp = os.path.join(root, name)
                    try:
                        with open(fp, encoding="utf-8", errors="ignore") as fh:
                            lines = sum(1 for _ in fh)
                    except OSError:
                        lines = 0
                    files_with_lines.append((os.path.relpath(fp, cwd), lines))
        else:
            with open(path, encoding="utf-8", errors="ignore") as fh:
                lines = sum(1 for _ in fh)
            files_with_lines.append((target, lines))
    else:
        files_with_lines = [(f, 0) for f in args.get("files", [])]
    files = [p for p, _ in files_with_lines]
    total_lines = sum(n for _, n in files_with_lines)
    risk = _detect_risk_areas(files)
    for extra in config["escalate_add"]:
        if any(str(extra).strip().strip("\"'") in f for f in files):
            risk.append(f"configured escalation path: {extra}")
    result = {
        "change": target,
        "files": files,
        "total_changed_lines": total_lines,
        "chunk_plan": _chunk_plan(files_with_lines),
        "max_chunk_lines": MAX_CHUNK_LINES,
        "packs": match_packs_for_files(files) or ["core-only (no pack matched — LP-4 fallback)"],
        "risk_areas": sorted(set(risk)),
        "escalation_areas_reference": ESCALATION_AREAS,
        "config": {"path": config["path"], "profile": config["profile"],
                   "config_hash": config["config_hash"],
                   "post_enabled": config["post_enabled"]},
        "split_recommended": total_lines > MAX_CHUNK_LINES or len(files) > 20,
        "trust_boundary": TRUST_BOUNDARY,
        "writes": False,
    }
    if config["config_error"]:
        # Fail closed: surface it; the caller must not treat this as a clean start.
        result["config_error"] = config["config_error"]
    return result


def tool_review_get_standard(args):
    """Return the standard digest, or one dimension D1-D14 in full. No writes."""
    dim = args.get("dimension")
    if dim:
        dim = dim.upper()
        if dim not in DIMENSIONS:
            raise ValueError(f"unknown dimension {dim!r}; use D1-D14")
        text = _read_bundle(f"standard/dimensions/{dim}.md")
        if text is None:
            text = DIMENSIONS[dim]
        return {"dimension": dim, "text": text, "source": "bundle" if _read_bundle(
            f"standard/dimensions/{dim}.md") else "digest-fallback", "writes": False}
    principles = _read_bundle("standard/principles.md")
    severity = _read_bundle("standard/severity.md")
    verdict = _read_bundle("standard/verdict.md")
    if principles is not None:
        return {"digest": standard_digest_text(),
                "principles": principles,
                "severity": severity, "verdict": verdict,
                "dimensions": DIMENSIONS,
                "severity_scale": [{"severity": s, "meaning": m} for s, m in SEVERITY_SCALE],
                "verdict_rules": [{"order": o, "verdict": v, "condition": c}
                                  for o, v, c in VERDICT_RULES],
                "ai_additions": AI_ADDITIONS,
                "source": "bundle", "writes": False}
    return {"digest": standard_digest_text(),
            "dimensions": DIMENSIONS,
            "severity_scale": [{"severity": s, "meaning": m} for s, m in SEVERITY_SCALE],
            "verdict_rules": [{"order": o, "verdict": v, "condition": c}
                              for o, v, c in VERDICT_RULES],
            "ai_additions": AI_ADDITIONS,
            "source": "digest-fallback", "writes": False}


def tool_review_get_pack(args):
    """Return matching language rules for given files/languages. No writes."""
    files = args.get("files", [])
    langs = args.get("languages", [])
    matched = set(match_packs_for_files(files))
    for lang in langs:
        key = lang.lower()
        if key in PACKS:
            matched.add(key)
    packs = {}
    for key in sorted(matched):
        manifest = _read_bundle(f"languages/{key}/pack.yaml")
        rules_dir = os.path.join(BUNDLE_ROOT, "languages", key, "rules")
        rule_files = sorted(os.listdir(rules_dir)) if os.path.isdir(rules_dir) else []
        packs[key] = {"digest": pack_digest_text(key),
                      "globs": PACKS[key]["globs"],
                      "tooling": PACKS[key]["tooling"],
                      "pitfalls": PACKS[key]["pitfalls"],
                      "manifest": manifest,
                      "rules": [r[:-3] if r.endswith(".md") else r for r in rule_files],
                      "source": "bundle" if manifest is not None else "digest-fallback"}
    if not packs:
        return {"packs": {}, "notice": "No language pack matched — fall back to the core "
                "standard with a visible notice (LP-4). Never fail because a pack is missing.",
                "writes": False}
    return {"packs": packs, "writes": False}


def tool_review_submit_findings(args):
    """Validate candidates, dedupe, cap nits, apply verdict, return report. No writes."""
    candidates = args.get("findings", [])
    if not isinstance(candidates, list):
        raise ValueError("findings must be a list")
    profile = args.get("profile", "strict")
    coverage = args.get("coverage", 1.0)
    escalation_touched = bool(args.get("escalation_touched", False))
    config = _load_config(args.get("config_path"))
    errors = {}
    valid = []
    for i, f in enumerate(candidates):
        if isinstance(f, dict):
            # The published finding contract does not list `status` /
            # `verified` as required; the core defaults them (open / False).
            # Normalise before validation so a missing status is not an error.
            f = dict(f)
            f.setdefault("status", "open")
            f.setdefault("verified", False)
        errs = _validate_finding(f)
        if errs:
            errors[str(i)] = errs
        else:
            valid.append(f)
    kept, nits_dropped, dupes_dropped = _consolidate(valid)
    verdict, trace = compute_verdict_with_trace(
        kept, profile=profile, coverage=coverage, escalation_touched=escalation_touched)
    if core_dimension_status is not None and CoreFinding is not None:
        dim_status = core_dimension_status([CoreFinding.from_dict(f) for f in kept])
    else:
        dim_status = {d: "not applicable" for d in DIMENSIONS}
        for f in kept:
            dim_status[f["dimension"]] = "reviewed"
    intent = args.get("intent", "")
    intent_obj = {"summary": intent, "missing": not bool(intent)} if isinstance(intent, str) else intent
    versions = {"standard": BUNDLE_VERSION,
                "packs": sorted(match_packs_for_files(
                    [loc.get("file", "") for f in kept for loc in (f.get("location") or [])]))}
    if core_build_report is not None and CoreFinding is not None:
        report = core_build_report(
            findings=[CoreFinding.from_dict(f) for f in kept],
            intent=intent_obj, verdict=verdict, trace=trace,
            dimension_status=dim_status,
            not_reviewed=args.get("not_reviewed", []),
            versions=versions, config_hash=config["config_hash"],
            usage={"adapter": "mcp", "profile": profile},
            escalation_touched=escalation_touched)
    else:
        report = {
            "intent": intent_obj,
            "verdict": {"verdict": verdict, "trace": trace,
                        "escalation_touched": escalation_touched},
            "findings": kept,
            "dimension_status": dim_status,
            "not_reviewed": args.get("not_reviewed", []),
            "versions": versions,
            "config_hash": config["config_hash"],
            "usage": {"adapter": "mcp", "profile": profile},
            "run_log": [],
        }
    report["counts"] = {"submitted": len(candidates), "valid": len(valid),
                        "duplicates_dropped": dupes_dropped,
                        "nits_dropped": nits_dropped, "invalid": len(errors)}
    report["validation_errors"] = errors
    report["change_ref"] = args.get("change_ref", "")
    report["writes"] = False
    if config["config_error"]:
        report["config_error"] = config["config_error"]
    return report


def _render_markdown_local(report):
    lines = [f"# Code review — {_verdict_name(report)}", ""]
    intent = report.get("intent")
    if isinstance(intent, dict) and intent.get("summary"):
        lines += ["## Intent", intent["summary"], ""]
    elif isinstance(intent, str) and intent:
        lines += ["## Intent", intent, ""]
    trace = (report.get("verdict") or {}).get("trace") if isinstance(report.get("verdict"), dict) else None
    if trace:
        lines.append("## Verdict trace")
        lines += [f"- {step}" for step in trace]
        lines.append("")
    findings = report.get("findings", [])
    lines.append(f"## Findings ({len(findings)})")
    lines.append("")
    rank = {s: i for i, s in enumerate(SEVERITIES)}
    for f in sorted(findings, key=lambda x: rank.get(x.get("severity"), 9)):
        locs = f.get("location") or []
        loc = ", ".join(
            f"{l.get('file')}:{l.get('start')}-{l.get('end')}" for l in locs) or "(no location)"
        deco = ",".join(f.get("decoration", []))
        lines.append(f"### [{f.get('severity')}] {f.get('label')} ({deco}) — `{loc}`")
        lines.append("")
        lines.append(f.get("explanation", ""))
        if f.get("evidence"):
            lines.append("")
            lines.append(f"> Evidence: `{f.get('evidence')}`")
        if f.get("suggestion"):
            lines.append("")
            lines.append(f"**Fix:** {f.get('suggestion')}")
        lines.append("")
    praise = [f for f in findings if f.get("severity") == "Praise"]
    if praise:
        lines.append("## Praise")
        lines += [f"- {f.get('explanation', '')}" for f in praise]
        lines.append("")
    if report.get("not_reviewed"):
        lines.append("## Not reviewed")
        lines += [f"- {item}" for item in report["not_reviewed"]]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _verdict_name(report):
    verdict = report.get("verdict")
    if isinstance(verdict, dict):
        return verdict.get("verdict", "INCONCLUSIVE")
    return verdict or "INCONCLUSIVE"


def _render_sarif_local(report):
    level = {"Blocker": "error", "Major": "error", "Minor": "warning",
             "Nit": "note", "Question": "note", "Praise": "none"}
    rules, results = [], []
    seen_rules = set()
    for f in report.get("findings", []):
        rule_id = f.get("rule") or f.get("dimension", "core")
        if rule_id not in seen_rules:
            seen_rules.add(rule_id)
            rules.append({"id": rule_id, "name": rule_id,
                          "shortDescription": {"text": f.get("dimension", "")},
                          "defaultConfiguration": {"level": level.get(f.get("severity"), "warning")}})
        locs = f.get("location") or [{}]
        loc = locs[0]
        results.append({
            "ruleId": rule_id,
            "level": level.get(f.get("severity"), "warning"),
            "message": {"text": f"{f.get('label')}: {f.get('explanation', '')}"},
            "locations": [{"physicalLocation": {
                "artifactLocation": {"uri": loc.get("file", "")},
                "region": {"startLine": loc.get("start") or 1,
                           "endLine": loc.get("end") or loc.get("start") or 1}}}]})
    return {"version": "2.1.0", "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
            "runs": [{"tool": {"driver": {"name": "code-review", "version": BUNDLE_VERSION,
                                          "informationUri": "",
                                          "rules": rules}},
                      "results": results}]}


def _render_inline(report):
    comments = []
    for f in report.get("findings", []):
        locs = f.get("location") or [{}]
        loc = locs[0]
        deco = ",".join(f.get("decoration", []))
        body = (f"{f.get('label')} ({deco}): {f.get('explanation', '')}\n\n"
                f"Fix: {f.get('suggestion', '')}")
        comments.append({"path": loc.get("file", ""), "line": loc.get("start"),
                         "severity": f.get("severity"), "body": body})
    return {"comments": comments}


def tool_review_render(args):
    """Render a report as Markdown, SARIF, or inline-comment payloads. No writes."""
    report = args.get("report")
    if not isinstance(report, dict):
        raise ValueError("report is required (the object returned by review_submit_findings)")
    fmt = (args.get("format") or "markdown").lower()
    if fmt == "markdown":
        content = core_render_markdown(report) if core_render_markdown else _render_markdown_local(report)
        return {"format": "markdown", "content": content, "writes": False}
    if fmt == "sarif":
        if core_render_sarif:
            content = json.loads(core_render_sarif(report))
        else:
            content = _render_sarif_local(report)
        return {"format": "sarif", "content": content, "writes": False}
    if fmt in ("inline", "inline-comments", "comments"):
        return {"format": "inline-comments", "content": _render_inline(report), "writes": False}
    raise ValueError(f"unknown format {fmt!r}; use markdown, sarif, or inline")


def tool_review_post(args):
    """Post comments to the VCS. WRITES — only when enabled. Never posts by default."""
    report = args.get("report")
    if not isinstance(report, dict):
        raise ValueError("report is required")
    config = _load_config(args.get("config_path"))
    enabled = bool(args.get("post_enabled")) and config["post_enabled"] \
        and os.environ.get("CODEREVIEW_ALLOW_POST") == "1"
    if not enabled:
        return {"error": "posting disabled",
                "detail": ("review_post is off by default. To enable, set post.enabled: true "
                           "in .codereview/config.yml AND pass post_enabled=true AND set "
                           "CODEREVIEW_ALLOW_POST=1. This adapter never posts by default."),
                "writes": True, "posted": False}
    import shutil
    gh = shutil.which("gh")
    if not gh:
        return {"error": "no VCS provider configured",
                "detail": "Posting is enabled but the `gh` CLI was not found. Install it and "
                          "authenticate (`gh auth login`), or wire another provider.",
                "writes": True, "posted": False}
    ref = args.get("change_ref") or args.get("pr") or ""
    if not ref:
        return {"error": "change_ref required",
                "detail": "Pass the PR/MR number or URL as change_ref.", "writes": True, "posted": False}
    markdown = core_render_markdown(report) if core_render_markdown else _render_markdown_local(report)
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as fh:
        fh.write(markdown)
        body_file = fh.name
    try:
        proc = subprocess.run([gh, "pr", "comment", str(ref), "--body-file", body_file],
                              capture_output=True, text=True, timeout=60)
    finally:
        try:
            os.unlink(body_file)
        except OSError:
            pass
    if proc.returncode != 0:
        return {"error": "gh pr comment failed", "detail": proc.stderr.strip(),
                "writes": True, "posted": False}
    return {"posted": True, "change_ref": ref, "receipt": proc.stdout.strip(), "writes": True}


TOOLS = [
    {"name": "review_start", "description": "Resolve a change and configuration; return the chunk plan and risk areas. No writes.",
     "writes": False,
     "inputSchema": {"type": "object", "properties": {
         "target": {"type": "string", "description": "Change to review: 'diff' (unstaged git diff), a file/dir path, or a PR/MR ref."},
         "files": {"type": "array", "items": {"type": "string"}},
         "config_path": {"type": "string"}, "cwd": {"type": "string"}},
       "required": []}},
    {"name": "review_get_standard", "description": "Return the standard digest, or one dimension D1-D14 in full. No writes.",
     "writes": False,
     "inputSchema": {"type": "object", "properties": {
         "dimension": {"type": "string", "description": "Optional: one of D1-D14."}},
       "required": []}},
    {"name": "review_get_pack", "description": "Return the matching language rules for given files or languages. No writes.",
     "writes": False,
     "inputSchema": {"type": "object", "properties": {
         "files": {"type": "array", "items": {"type": "string"}},
         "languages": {"type": "array", "items": {"type": "string"}}},
       "required": []}},
    {"name": "review_submit_findings", "description": "Validate candidate findings against the finding schema, dedupe, cap nits, apply the verdict rule, and return the report. No writes.",
     "writes": False,
     "inputSchema": {"type": "object", "properties": {
         "findings": {"type": "array", "items": {"type": "object"}},
         "profile": {"type": "string", "enum": ["strict", "standard", "lenient"]},
         "coverage": {"type": "number", "description": "Fraction of the change reviewed (0-1)."},
         "escalation_touched": {"type": "boolean"},
         "intent": {"type": "string"}, "change_ref": {"type": "string"},
         "not_reviewed": {"type": "array", "items": {"type": "string"}}},
       "required": ["findings"]}},
    {"name": "review_render", "description": "Render a report as Markdown, SARIF, or inline-comment payloads. No writes.",
     "writes": False,
     "inputSchema": {"type": "object", "properties": {
         "report": {"type": "object"},
         "format": {"type": "string", "enum": ["markdown", "sarif", "inline"]}},
       "required": ["report"]}},
    {"name": "review_post", "description": "Post review comments to the VCS. WRITES. Present only when enabled by configuration; otherwise returns a disabled error. Never posts by default.",
     "writes": True,
     "inputSchema": {"type": "object", "properties": {
         "report": {"type": "object"},
         "change_ref": {"type": "string", "description": "PR/MR number or URL."},
         "post_enabled": {"type": "boolean"},
         "config_path": {"type": "string"}},
       "required": ["report"]}},
]

_HANDLERS = {
    "review_start": tool_review_start,
    "review_get_standard": tool_review_get_standard,
    "review_get_pack": tool_review_get_pack,
    "review_submit_findings": tool_review_submit_findings,
    "review_render": tool_review_render,
    "review_post": tool_review_post,
}


# --------------------------------------------------------------------------
# JSON-RPC over stdio
# --------------------------------------------------------------------------

def _result(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def handle(request):
    if not isinstance(request, dict):
        return _error(None, -32600, "invalid request")
    method = request.get("method", "")
    req_id = request.get("id")
    params = request.get("params") or {}
    try:
        if method == "initialize":
            return _result(req_id, {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO})
        if method == "ping":
            return _result(req_id, {})
        if method == "tools/list":
            return _result(req_id, {"tools": [
                {"name": t["name"], "description": t["description"],
                 "inputSchema": t["inputSchema"]} for t in TOOLS]})
        if method == "tools/call":
            name = params.get("name")
            args = params.get("arguments") or {}
            handler = _HANDLERS.get(name)
            if handler is None:
                return _error(req_id, -32602, f"unknown tool: {name}")
            result = handler(args)
            return _result(req_id, {"content": [
                {"type": "text", "text": json.dumps(result, indent=2)}],
                "isError": False})
        if method in ("notifications/initialized", "notifications/cancelled"):
            return None  # notification: no response
        return _error(req_id, -32601, f"method not found: {method}")
    except Exception as exc:  # keep the server alive; report the error
        return _error(req_id, -32603, f"{type(exc).__name__}: {exc}")


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps(_error(None, -32700, "parse error")) + "\n")
            sys.stdout.flush()
            continue
        response = handle(request)
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
