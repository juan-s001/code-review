#!/usr/bin/env python3
"""Validate every language pack under languages/.

Stdlib only. Run from anywhere:

    python3 languages/validate.py

Checks, per pack (languages/<lang>/):
  - pack.yaml exists and declares id, version (semver), extends,
    detect.globs + detect.manifests, tooling (lint, format, types,
    test, security), ingest.sarif, severity_floor, frameworks, rules.
  - pack id matches the directory name; version is X.Y.Z.
  - every rule listed in pack.yaml has a rules/<id>.md file and vice versa.
  - every rule file has front-matter id, dimension (D1-D14),
    default_severity (Blocker/Major/Minor/Nit/Question/Praise),
    applies_to, golden; the id matches the filename and is unique
    across all packs; golden ids look like GC-NN.
  - every rule file has non-empty Intent, Detect, Bad, Good and
    Reviewer guidance sections, and Bad/Good each contain a fenced
    code block.
  - severity_floor entries name real rules of this pack and match
    the rule's default_severity.
  - CHANGELOG.md exists and records a 1.0.0 entry.

Exit code 0 when everything passes, 1 otherwise. Prints a per-pack
summary and every error found.
"""

from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEVERITIES = {"Blocker", "Major", "Minor", "Nit", "Question", "Praise"}
DIMENSIONS = {f"D{i}" for i in range(1, 15)}
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
GOLDEN = re.compile(r"^GC-\d+$")
SECTIONS = ["Intent", "Detect", "Bad", "Good", "Reviewer guidance"]
TOOLING_KEYS = {"lint", "format", "types", "test", "security"}


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _parse_inline_list(value: str) -> list:
    value = value.strip()
    if value == "{}":
        return []
    if not (value.startswith("[") and value.endswith("]")):
        return [value] if value else []
    inner = value[1:-1].strip()
    if not inner:
        return []
    return [_unquote(part.strip()) for part in inner.split(",")]


def parse_yaml_subset(path: str) -> dict:
    """Minimal YAML reader for the flat shape pack.yaml uses.

    Supports top-level `key: value` (scalar or inline list), nested
    one-level maps under `key:`, and block lists under `key:`.
    Raises ValueError on anything it cannot understand.
    """
    data: dict = {}
    current_key: str | None = None
    current_sub: dict | list | None = None
    with open(path, encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, 1):
            line = raw.rstrip("\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            indent = len(line) - len(line.lstrip())
            stripped = line.strip()
            if indent == 0:
                if ":" not in stripped:
                    raise ValueError(f"{path}:{lineno}: cannot parse {line!r}")
                key, _, value = stripped.partition(":")
                key, value = key.strip(), value.strip()
                current_key = key
                if value == "":
                    current_sub = {}
                    data[key] = current_sub
                elif value.startswith("[") or value == "{}":
                    data[key] = _parse_inline_list(value)
                    current_sub = None
                else:
                    data[key] = _unquote(value)
                    current_sub = None
            elif indent == 2 and current_key is not None:
                if current_sub is None:
                    current_sub = {}
                    data[current_key] = current_sub
                if stripped.startswith("- "):
                    if isinstance(current_sub, dict) and not current_sub:
                        lst: list = []
                        data[current_key] = lst
                        current_sub = lst
                    if not isinstance(current_sub, list):
                        raise ValueError(f"{path}:{lineno}: mixed map/list under {current_key}")
                    current_sub.append(_unquote(stripped[2:].strip()))
                elif ":" in stripped:
                    if not isinstance(current_sub, dict):
                        raise ValueError(f"{path}:{lineno}: list item in map under {current_key}")
                    key, _, value = stripped.partition(":")
                    key, value = key.strip(), value.strip()
                    if value == "":
                        current_sub[key] = {}
                    elif value.startswith("[") or value == "{}":
                        current_sub[key] = _parse_inline_list(value)
                    else:
                        current_sub[key] = _unquote(value)
                else:
                    raise ValueError(f"{path}:{lineno}: cannot parse {line!r}")
            else:
                raise ValueError(f"{path}:{lineno}: unexpected indent in {line!r}")
    return data


def parse_rule(path: str) -> tuple[dict, dict]:
    """Return (front-matter, sections) for a rule file."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        raise ValueError(f"{path}: missing front-matter block")
    front: dict = {}
    for line in match.group(1).splitlines():
        if not line.strip():
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if value.startswith("["):
            front[key.strip()] = _parse_inline_list(value)
        else:
            front[key.strip()] = _unquote(value)
    body = text[match.end():]
    sections: dict = {}
    current: str | None = None
    for line in body.splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1)
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return front, {k: "\n".join(v).strip() for k, v in sections.items()}


def main() -> int:
    errors: list[str] = []
    packs: dict[str, int] = {}
    seen_rule_ids: dict[str, str] = {}

    pack_dirs = sorted(
        d for d in os.listdir(HERE)
        if os.path.isdir(os.path.join(HERE, d)) and not d.startswith("_")
    )
    if not pack_dirs:
        print("ERROR: no packs found")
        return 1

    for pack_id in pack_dirs:
        pdir = os.path.join(HERE, pack_id)
        manifest = os.path.join(pdir, "pack.yaml")
        rules_dir = os.path.join(pdir, "rules")
        changelog = os.path.join(pdir, "CHANGELOG.md")
        count = 0

        if not os.path.isfile(manifest):
            errors.append(f"{pack_id}: missing pack.yaml")
            continue
        try:
            pack = parse_yaml_subset(manifest)
        except ValueError as exc:
            errors.append(str(exc))
            continue

        if pack.get("id") != pack_id:
            errors.append(f"{pack_id}: pack.yaml id {pack.get('id')!r} != directory name")
        version = str(pack.get("version", ""))
        if not SEMVER.match(version):
            errors.append(f"{pack_id}: version {version!r} is not semver X.Y.Z")
        if not pack.get("extends"):
            errors.append(f"{pack_id}: missing extends (expected core >=1.0 <2.0)")
        detect = pack.get("detect")
        if not isinstance(detect, dict) or not detect.get("globs"):
            errors.append(f"{pack_id}: detect.globs missing or empty")
        if not isinstance(detect, dict) or "manifests" not in detect:
            errors.append(f"{pack_id}: detect.manifests missing")
        tooling = pack.get("tooling")
        if not isinstance(tooling, dict):
            errors.append(f"{pack_id}: tooling missing")
        else:
            missing = TOOLING_KEYS - set(tooling)
            if missing:
                errors.append(f"{pack_id}: tooling missing keys: {sorted(missing)}")
            for key, value in tooling.items():
                if not str(value).strip():
                    errors.append(f"{pack_id}: tooling.{key} is empty")
        ingest = pack.get("ingest")
        if not isinstance(ingest, dict) or not ingest.get("sarif"):
            errors.append(f"{pack_id}: ingest.sarif missing or empty")
        if "severity_floor" not in pack:
            errors.append(f"{pack_id}: severity_floor missing")
        if "frameworks" not in pack:
            errors.append(f"{pack_id}: frameworks missing")
        listed = pack.get("rules")
        if not isinstance(listed, list) or not listed:
            errors.append(f"{pack_id}: rules list missing or empty")
            listed = listed if isinstance(listed, list) else []

        if not os.path.isfile(changelog):
            errors.append(f"{pack_id}: missing CHANGELOG.md")
        else:
            with open(changelog, encoding="utf-8") as fh:
                if "1.0.0" not in fh.read():
                    errors.append(f"{pack_id}: CHANGELOG.md has no 1.0.0 entry")

        files_on_disk = set()
        if os.path.isdir(rules_dir):
            files_on_disk = {
                f[:-3] for f in os.listdir(rules_dir) if f.endswith(".md")
            }
        else:
            errors.append(f"{pack_id}: missing rules/ directory")

        for rule_id in listed:
            if rule_id not in files_on_disk:
                errors.append(f"{pack_id}: rule {rule_id} listed in pack.yaml but no rules/{rule_id}.md")
        for rule_id in sorted(files_on_disk):
            if rule_id not in listed:
                errors.append(f"{pack_id}: rules/{rule_id}.md exists but is not listed in pack.yaml")

        rule_severities: dict[str, str] = {}
        for rule_id in sorted(files_on_disk):
            path = os.path.join(rules_dir, rule_id + ".md")
            try:
                front, sections = parse_rule(path)
            except ValueError as exc:
                errors.append(str(exc))
                continue
            count += 1
            if front.get("id") != rule_id:
                errors.append(f"{pack_id}/{rule_id}: front-matter id {front.get('id')!r} != filename")
            if rule_id in seen_rule_ids:
                errors.append(f"{rule_id}: duplicate rule id (also in {seen_rule_ids[rule_id]})")
            else:
                seen_rule_ids[rule_id] = pack_id
            if front.get("dimension") not in DIMENSIONS:
                errors.append(f"{rule_id}: dimension {front.get('dimension')!r} not in D1-D14")
            sev = front.get("default_severity")
            if sev not in SEVERITIES:
                errors.append(f"{rule_id}: default_severity {sev!r} invalid")
            else:
                rule_severities[rule_id] = sev
            if not isinstance(front.get("applies_to"), list):
                errors.append(f"{rule_id}: applies_to missing or not a list")
            if not isinstance(front.get("golden"), list):
                errors.append(f"{rule_id}: golden missing or not a list")
            else:
                for gold in front["golden"]:
                    if not GOLDEN.match(str(gold)):
                        errors.append(f"{rule_id}: golden id {gold!r} does not look like GC-NN")
            for section in SECTIONS:
                if section not in sections or not sections[section]:
                    errors.append(f"{rule_id}: missing or empty '## {section}' section")
            for section in ("Bad", "Good"):
                body = sections.get(section, "")
                if "```" not in body:
                    errors.append(f"{rule_id}: '## {section}' has no fenced code block")
            if "Justification" in sections and front.get("dimension") == "D5":
                errors.append(f"{rule_id}: a D5 (security) rule must never carry a lowered-severity Justification")
        floor = pack.get("severity_floor")
        if isinstance(floor, dict):
            for rule_id, sev in floor.items():
                if rule_id not in rule_severities:
                    errors.append(f"{pack_id}: severity_floor names unknown rule {rule_id}")
                elif rule_severities[rule_id] != sev:
                    errors.append(
                        f"{pack_id}: severity_floor {rule_id}={sev} != "
                        f"rule default_severity {rule_severities[rule_id]}"
                    )
        packs[pack_id] = count

    total = sum(packs.values())
    for pack_id in sorted(packs):
        print(f"  {pack_id}: {packs[pack_id]} rules")
    print(f"TOTAL: {total} rules across {len(packs)} packs")
    if errors:
        print(f"\n{len(errors)} error(s):")
        for err in errors:
            print(f"  FAIL {err}")
        return 1
    print("OK: all packs valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
