"""New finding contract (Code Review Feature v1).

Shared contract (all agents use it exactly):
- Severity: Blocker, Major, Minor, Nit, Question, Praise
- Label: issue, suggestion, question, nit, praise, thought
- Decoration: blocking or non-blocking, plus tags e.g. security
- Finding fields (all required unless noted): id, fingerprint, label,
  decoration, severity, dimension (D1-D14), location (list of
  {file, start, end, commit}), evidence (exact excerpt from code),
  explanation, suggestion (required for issues), confidence
  (high/medium/low), rule (if applicable), verified (bool),
  status (open/resolved/overridden).
- Fingerprint = sha256(rule + "|" + file + "|" + enclosing_symbol
  + "|" + normalized evidence), hex first 12 chars, format
  "rule:file:symbol:hash12". Stable across line shifts (no line
  numbers in the fingerprint).
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

SEVERITIES = ("Blocker", "Major", "Minor", "Nit", "Question", "Praise")
SEVERITY_RANK = {"Blocker": 0, "Major": 1, "Minor": 2, "Question": 3, "Nit": 4, "Praise": 5}
LABELS = ("issue", "suggestion", "question", "nit", "praise", "thought")
DIMENSIONS = tuple(f"D{i}" for i in range(1, 15))
CONFIDENCES = ("high", "medium", "low")
STATUSES = ("open", "resolved", "overridden")
MAX_NITS_DEFAULT = 5


def normalize_evidence(evidence: str) -> str:
    """Collapse whitespace so the same code formats to one fingerprint."""
    return re.sub(r"\s+", " ", (evidence or "").strip())


def compute_fingerprint(rule: str, file: str, enclosing_symbol: str, evidence: str) -> str:
    """sha256(rule|file|symbol|normalized evidence), first 12 hex chars.

    Format: "rule:file:symbol:hash12". No line numbers, so the
    fingerprint survives line shifts.
    """
    rule = rule or "core"
    symbol = enclosing_symbol or ""
    payload = "|".join([rule, file or "", symbol, normalize_evidence(evidence)])
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]
    return f"{rule}:{file}:{symbol}:{digest}"


def make_id(fingerprint: str) -> str:
    """Stable short id ``f-xxxx`` derived from the fingerprint hash."""
    tail = fingerprint.rsplit(":", 1)[-1]
    return f"f-{tail[:4]}"


@dataclass
class Finding:
    id: str = ""
    fingerprint: str = ""
    label: str = "issue"
    decoration: list[str] = field(default_factory=lambda: ["non-blocking"])
    severity: str = "Minor"
    dimension: str = "D1"
    location: list[dict] = field(default_factory=list)
    evidence: str = ""
    explanation: str = ""
    suggestion: str = ""
    confidence: str = "medium"
    rule: str = ""
    verified: bool = False
    status: str = "open"
    enclosing_symbol: str = ""

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"invalid severity: {self.severity!r}")
        if self.label not in LABELS:
            raise ValueError(f"invalid label: {self.label!r}")
        if self.dimension not in DIMENSIONS:
            raise ValueError(f"invalid dimension: {self.dimension!r}")
        if self.confidence not in CONFIDENCES:
            raise ValueError(f"invalid confidence: {self.confidence!r}")
        if self.status not in STATUSES:
            raise ValueError(f"invalid status: {self.status!r}")
        if not self.decoration or not all(
            d in ("blocking", "non-blocking") or d for d in self.decoration
        ):
            raise ValueError(f"invalid decoration: {self.decoration!r}")
        if not self.location:
            raise ValueError("finding requires at least one location")
        for loc in self.location:
            if "file" not in loc:
                raise ValueError("each location requires 'file'")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "fingerprint": self.fingerprint,
            "label": self.label,
            "decoration": list(self.decoration),
            "severity": self.severity,
            "dimension": self.dimension,
            "location": [dict(loc) for loc in self.location],
            "evidence": self.evidence,
            "explanation": self.explanation,
            "suggestion": self.suggestion,
            "confidence": self.confidence,
            "rule": self.rule,
            "verified": self.verified,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Finding":
        return cls(
            id=str(data.get("id", "")),
            fingerprint=str(data.get("fingerprint", "")),
            label=str(data.get("label", "issue")),
            decoration=list(data.get("decoration", ["non-blocking"])),
            severity=str(data.get("severity", "Minor")),
            dimension=str(data.get("dimension", "D1")),
            location=[dict(loc) for loc in data.get("location", [])],
            evidence=str(data.get("evidence", "")),
            explanation=str(data.get("explanation", "")),
            suggestion=str(data.get("suggestion", "")),
            confidence=str(data.get("confidence", "medium")),
            rule=str(data.get("rule", "")),
            verified=bool(data.get("verified", False)),
            status=str(data.get("status", "open")),
        )


def make_finding(
    *,
    label: str,
    decoration: list[str],
    severity: str,
    dimension: str,
    location: list[dict],
    evidence: str,
    explanation: str,
    suggestion: str = "",
    confidence: str = "medium",
    rule: str = "",
    verified: bool = False,
    status: str = "open",
    enclosing_symbol: str = "",
) -> Finding:
    """Build a Finding, computing fingerprint + stable id."""
    first_file = location[0].get("file", "") if location else ""
    fingerprint = compute_fingerprint(rule, first_file, enclosing_symbol, evidence)
    return Finding(
        id=make_id(fingerprint),
        fingerprint=fingerprint,
        label=label,
        decoration=list(decoration),
        severity=severity,
        dimension=dimension,
        location=[dict(loc) for loc in location],
        evidence=evidence,
        explanation=explanation,
        suggestion=suggestion,
        confidence=confidence,
        rule=rule,
        verified=verified,
        status=status,
        enclosing_symbol=enclosing_symbol,
    )


def validate_finding(data: dict) -> list[str]:
    """Validate a finding dict against the contract. Returns error list (empty = valid).

    ``status`` and ``verified`` have defaults (``"open"`` / ``False``):
    a finding that omits them is valid and is read as open/unverified,
    matching the MCP adapter (which defaults them) and ``Finding.from_dict``.
    An explicitly invalid value is still an error.
    """
    errors: list[str] = []
    if data.get("severity") not in SEVERITIES:
        errors.append(f"severity must be one of {SEVERITIES}")
    if data.get("label") not in LABELS:
        errors.append(f"label must be one of {LABELS}")
    if data.get("dimension") not in DIMENSIONS:
        errors.append(f"dimension must be one of {DIMENSIONS}")
    if data.get("confidence") not in CONFIDENCES:
        errors.append(f"confidence must be one of {CONFIDENCES}")
    if data.get("status", "open") not in STATUSES:
        errors.append(f"status must be one of {STATUSES}")
    if "verified" in data and not isinstance(data["verified"], bool):
        errors.append("verified must be a boolean")
    if not isinstance(data.get("decoration"), list) or not data.get("decoration"):
        errors.append("decoration must be a non-empty list")
    elif not any(d in ("blocking", "non-blocking") for d in data["decoration"]):
        errors.append("decoration must contain 'blocking' or 'non-blocking'")
    if not isinstance(data.get("location"), list) or not data.get("location"):
        errors.append("location must be a non-empty list")
    else:
        for loc in data["location"]:
            if not isinstance(loc, dict) or "file" not in loc:
                errors.append("each location must be an object with 'file'")
    if not str(data.get("evidence", "")).strip():
        errors.append("evidence is required (exact excerpt from code)")
    if not str(data.get("explanation", "")).strip():
        errors.append("explanation is required")
    if data.get("label") == "issue" and not str(data.get("suggestion", "")).strip():
        errors.append("suggestion is required for issues")
    if data.get("fingerprint"):
        fp = str(data["fingerprint"])
        if len(fp.rsplit(":", 1)[-1]) != 12:
            errors.append("fingerprint hash must be 12 hex chars")
    return errors


def dedupe_findings(findings: list[Finding]) -> list[Finding]:
    """Merge findings with the same fingerprint, merging location lists.

    Keeps the highest severity of the group and the first id/fingerprint.
    """
    grouped: dict[str, Finding] = {}
    order: list[str] = []
    for f in findings:
        key = f.fingerprint or compute_fingerprint(
            f.rule, f.location[0].get("file", "") if f.location else "",
            f.enclosing_symbol, f.evidence,
        )
        if key not in grouped:
            grouped[key] = f
            order.append(key)
            continue
        existing = grouped[key]
        seen = {(loc.get("file"), loc.get("start"), loc.get("end")) for loc in existing.location}
        for loc in f.location:
            if (loc.get("file"), loc.get("start"), loc.get("end")) not in seen:
                existing.location.append(dict(loc))
                seen.add((loc.get("file"), loc.get("start"), loc.get("end")))
        if SEVERITY_RANK[f.severity] < SEVERITY_RANK[existing.severity]:
            existing.severity = f.severity
            existing.label = f.label
            existing.decoration = list(f.decoration)
    return [grouped[k] for k in order]


def rank_findings(findings: list[Finding]) -> list[Finding]:
    """Rank by severity (Blocker first, Praise last), stable for ties."""
    return sorted(findings, key=lambda f: SEVERITY_RANK.get(f.severity, 3))


def cap_nits(findings: list[Finding], max_nits: int = MAX_NITS_DEFAULT) -> tuple[list[Finding], int]:
    """Cap nits at ``max_nits`` (default 5, P6/A6). Returns (kept, dropped_count)."""
    kept: list[Finding] = []
    nits = 0
    dropped = 0
    for f in findings:
        if f.severity == "Nit":
            nits += 1
            if nits > max_nits:
                dropped += 1
                continue
        kept.append(f)
    return kept, dropped


def consolidate(findings: list[Finding], max_nits: int = MAX_NITS_DEFAULT) -> tuple[list[Finding], int]:
    """Stage 6: dedupe, rank, cap nits. Returns (findings, nits_dropped)."""
    merged = dedupe_findings(findings)
    ranked = rank_findings(merged)
    return cap_nits(ranked, max_nits)
