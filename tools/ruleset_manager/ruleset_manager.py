#!/usr/bin/env python3
"""Configuration-driven Clash/Mihomo ruleset maintenance utility.

This module intentionally contains no service names, business classifications,
keyword extraction, or category precedence decisions. Those decisions live in
config.json and are executed mechanically here.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import ipaddress
import json
import os
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

VERSION = "1.1.0"


class RulesetError(RuntimeError):
    pass


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_config(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RulesetError(f"Cannot read config {path}: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema_version") != 1:
        raise RulesetError("Config must be an object with schema_version=1")
    if value.get("dry_run") is not True:
        raise RulesetError("Config dry_run must remain true; apply is CLI-only")
    return value


def safe_path(root: Path, relative: str) -> Path:
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts:
        raise RulesetError(f"Path must be relative to --root: {relative}")
    root_resolved = root.resolve()
    result = root_resolved / rel
    if result != root_resolved and root_resolved not in result.parents:
        raise RulesetError(f"Path escapes --root: {relative}")
    cursor = root_resolved
    for part in rel.parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise RulesetError(f"Refusing to follow symlink path: {relative}")
    return result


def classify_line(line: str) -> tuple[str, str] | None:
    """Return (kind, value). CIDRs are recognized before any domain handling."""
    value = line.strip()
    if not value or value.startswith("#"):
        return None
    value = value.split("#", 1)[0].strip()
    if not value:
        return None
    fields = [part.strip() for part in value.split(",")]
    if len(fields) > 1:
        kind = fields[0].upper()
        item = fields[1]
        if kind in {"IP-CIDR", "IP-CIDR6"}:
            try:
                network = ipaddress.ip_network(item, strict=False)
            except ValueError:
                return ("INVALID-CIDR", item)
            family_kind = "IP-CIDR" if network.version == 4 else "IP-CIDR6"
            return (family_kind, str(network))
        if kind in {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"}:
            return (kind, item.lower().rstrip("."))
        if kind.startswith("PROCESS-NAME"):
            return ("PROCESS-NAME", item)
        return (kind, item)
    try:
        network = ipaddress.ip_network(value, strict=False)
        return ("IP-CIDR" if network.version == 4 else "IP-CIDR6", str(network))
    except ValueError:
        pass
    try:
        address = ipaddress.ip_address(value)
        return ("IP-CIDR" if address.version == 4 else "IP-CIDR6", str(address))
    except ValueError:
        pass
    return ("DOMAIN-SUFFIX", value.lower().rstrip("."))


def iter_text_files(path: Path) -> Iterable[Path]:
    if path.is_file() and not path.is_symlink():
        yield path
    elif path.is_dir() and not path.is_symlink():
        for candidate in sorted(path.rglob("*")):
            if candidate.is_file() and not candidate.is_symlink():
                yield candidate


def read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        raise RulesetError(f"Cannot read {path}: {exc}") from exc


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def rule_inventory(root: Path, config: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    scope = config["scope"]
    files = set(scope.get("data_files", []))
    dirs = scope.get("whitelist_dirs", [])
    paths: list[Path] = []
    for dirname in dirs:
        paths.extend(iter_text_files(safe_path(root, dirname)))
    for rel in files:
        paths.extend(iter_text_files(safe_path(root, rel)))
    paths = sorted(set(paths), key=lambda p: p.relative_to(root).as_posix())

    rows: list[dict[str, Any]] = []
    per_file: dict[str, dict[str, Any]] = {}
    seen: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for path in paths:
        rel = path.relative_to(root).as_posix()
        counts: Counter[str] = Counter()
        raw_count = 0
        for line_no, raw in enumerate(read_lines(path), start=1):
            raw_count += 1
            parsed = classify_line(raw)
            if parsed is None:
                continue
            kind, value = parsed
            counts[kind] += 1
            row = {
                "path": rel,
                "line": line_no,
                "raw": raw.strip(),
                "kind": kind,
                "value": value,
                "category": rel.split("/", 1)[0] if "/" in rel else "GLOBAL",
            }
            rows.append(row)
            if kind in {"DOMAIN", "DOMAIN-SUFFIX"}:
                seen[value].append(row)
        per_file[rel] = {
            "bytes": path.stat().st_size,
            "lines": raw_count,
            "records": sum(counts.values()),
            "types": dict(sorted(counts.items())),
            "sha256": sha256(path.read_bytes()),
        }
    summary = {
        "files": len(paths),
        "records": len(rows),
        "types": dict(sorted(Counter(row["kind"] for row in rows).items())),
        "per_file": per_file,
        "duplicates": {domain: refs for domain, refs in seen.items() if len(refs) > 1},
    }
    return rows, summary


def configured_owner(domain: str, source_path: str, config: dict[str, Any]) -> dict[str, Any]:
    overrides = config.get("domain_ownership", [])
    for item in overrides:
        if item["domain"].lower().rstrip(".") == domain:
            return item
    return config.get("file_ownership", {}).get(source_path, {
        "category": source_path.split("/", 1)[0] if "/" in source_path else "GLOBAL",
        "service": "unclassified",
        "target": None,
        "priority": None,
        "reason": "No semantic file mapping exists in config; leave for review.",
    })


def build_analysis(root: Path, config: dict[str, Any], report_dir: Path) -> dict[str, Any]:
    rows, summary = rule_inventory(root, config)
    domain_rows: list[dict[str, Any]] = []
    ownership_refs: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        if row["kind"] not in {"DOMAIN", "DOMAIN-SUFFIX"}:
            continue
        owner = configured_owner(row["value"], row["path"], config)
        reason = owner.get("reason", "")
        domain_rows.append({
            "domain": row["value"], "service": owner.get("service", ""),
            "category": owner.get("owner_category", owner.get("category", row["category"])),
            "source": row["path"], "line": row["line"], "rule_type": row["kind"],
            "target": owner.get("target", ""), "priority": owner.get("priority", ""),
            "decision": owner.get("decision", "retain"), "reason": reason,
        })
        ownership_refs[row["value"]].append(row["path"])

    ownership_fields = ["domain", "service", "category", "source", "line", "rule_type", "target", "priority", "decision", "reason"]
    write_csv(root / "analysis/domain-ownership.csv", domain_rows, ownership_fields)

    conflict_rows: list[dict[str, Any]] = []
    for domain, refs in sorted(summary["duplicates"].items()):
        categories = sorted({r["category"] for r in refs})
        if len(refs) < 2:
            continue
        configured = next((x for x in config.get("domain_ownership", []) if x["domain"].lower().rstrip(".") == domain), None)
        global_refs = sorted({r["path"].split("/", 1)[0] for r in refs if r["category"] == "GLOBAL"})
        global_policy = config.get("global_control_policy", {})
        if configured:
            decision = configured.get("decision", "review")
            reason = configured.get("reason", "")
        elif global_refs:
            decision = "global-control-overrides"
            reason = "; ".join(global_policy.get(name, {}).get("reason", f"Global control list {name}.") for name in global_refs)
        else:
            decision = "review"
            reason = "Duplicate not resolved by config; preserve and review."
        conflict_rows.append({
            "kind": "exact-duplicate", "domain": domain,
            "sources": ";".join(f"{r['path']}:{r['line']}" for r in refs),
            "categories": ";".join(categories),
            "decision": decision,
            "reason": reason,
        })
    for conflict in config.get("parent_child_conflicts", []):
        conflict_rows.append({
            "kind": "parent-child", "domain": conflict["child"],
            "sources": f"{conflict.get('child_source','')};{conflict.get('parent_source','')}",
            "categories": f"{conflict.get('child_category','')};{conflict.get('parent_category','')}",
            "decision": conflict.get("decision", "review"),
            "reason": conflict.get("reason", ""),
        })
    write_csv(root / "analysis/conflicts.csv", conflict_rows,
              ["kind", "domain", "sources", "categories", "decision", "reason"])

    review_rows: list[dict[str, Any]] = []
    review_dir = safe_path(root, config.get("review", {}).get("directory", "review"))
    current_review_files = list(iter_text_files(review_dir))
    mappings = config.get("review_merge_map", [])
    mapping_index = {(m["source"], int(m["line"])): m for m in mappings}
    for path in current_review_files:
        rel = path.relative_to(root).as_posix()
        for line_no, raw in enumerate(read_lines(path), start=1):
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            mapping = mapping_index.get((rel, line_no))
            review_rows.append({
                "source": rel, "line": line_no, "rule": raw.strip(),
                "target": mapping.get("target", "") if mapping else "",
                "decision": mapping.get("decision", "pending") if mapping else "pending",
                "reason": mapping.get("reason", "No exact line decision in config; retain in review.") if mapping else "No exact line decision in config; retain in review.",
            })
    write_csv(root / "analysis/review-ownership.csv", review_rows,
              ["source", "line", "rule", "target", "decision", "reason"])

    unresolved_rows = list(config.get("unresolved_items", []))
    write_csv(root / "analysis/unresolved.csv", unresolved_rows,
              ["id", "status", "item", "source", "risk", "required_action"])

    audit = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "tool_version": VERSION,
        "root": str(root),
        "summary": {k: v for k, v in summary.items() if k != "duplicates"},
        "exact_duplicate_domain_count": len(summary["duplicates"]),
        "business_duplicate_count": sum(1 for d, refs in summary["duplicates"].items()
                                        if len({r["category"] for r in refs if r["category"] in config["scope"]["exclusive_categories"]}) > 1),
        "review_rows_current": len(review_rows),
        "historical_review": config.get("review", {}).get("historical_audit", {}),
        "unresolved_items": len(unresolved_rows),
        "files": summary["per_file"],
    }
    out = root / "analysis/audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    profile_status = validate_precedence(root, config)
    priority_path = root / "analysis/ai-priority.md"
    priority_path.write_text(render_priority_report(profile_status, config), encoding="utf-8")
    return {"audit": audit, "domain_rows": domain_rows, "conflicts": conflict_rows,
            "review_rows": review_rows, "unresolved": unresolved_rows,
            "precedence": profile_status}


def validate_precedence(root: Path, config: dict[str, Any]) -> dict[str, Any]:
    profile_rel = config.get("rule_precedence", {}).get("profile", "profiles/ProRules.yaml")
    expanded_rel = config.get("rule_precedence", {}).get("expanded_profile", "profiles/ProRules-rules.yaml")
    profile = safe_path(root, profile_rel)
    expanded = safe_path(root, expanded_rel)
    if not profile.exists():
        return {"status": "missing", "profile": profile_rel, "checks": []}
    text = profile.read_text(encoding="utf-8", errors="replace")
    rules_start = text.find("prepend-rules:")
    prepend = text[rules_start:].splitlines() if rules_start >= 0 else []
    rules = [line.lstrip()[2:].strip(" '\"") for line in prepend if line.lstrip().startswith("- ")]
    ai_providers = config.get("rule_precedence", {}).get("ai_provider_names", [])
    ordinary_providers = config.get("rule_precedence", {}).get("ordinary_provider_names", [])
    positions = {name: next((i for i, rule in enumerate(rules) if rule.startswith(f"RULE-SET,{name},")), None)
                 for name in ai_providers + ordinary_providers}
    checks: list[dict[str, Any]] = []
    ai_positions = [positions[n] for n in ai_providers if positions.get(n) is not None]
    ordinary_positions = [positions[n] for n in ordinary_providers if positions.get(n) is not None]
    checks.append({"name": "AI providers precede ordinary providers",
                   "pass": bool(ai_positions) and bool(ordinary_positions) and max(ai_positions) < min(ordinary_positions),
                   "detail": {"ai_last": max(ai_positions) if ai_positions else None,
                              "ordinary_first": min(ordinary_positions) if ordinary_positions else None}})
    missing_providers = [name for name in ai_providers + ordinary_providers if positions.get(name) is None]
    checks.append({"name": "Configured provider references exist",
                   "pass": not missing_providers,
                   "detail": {"missing": missing_providers}})
    keyword_set_names = set(config.get("rule_precedence", {}).get("ai_keyword_rule_set_names", []))
    keyword = [i for i, rule in enumerate(rules)
               if (rule.startswith("DOMAIN-KEYWORD,") and
                   any(f",{target}" in rule for target in config.get("rule_precedence", {}).get("ai_targets", [])))
               or any(rule.startswith(f"RULE-SET,{name},") for name in keyword_set_names)]
    ai_first_provider = min(ai_positions) if ai_positions else None
    checks.append({"name": "AI keywords precede AI providers",
                   "pass": bool(keyword) and ai_first_provider is not None and max(keyword) < ai_first_provider,
                   "detail": {"keyword_last": max(keyword) if keyword else None,
                              "ai_first_provider": ai_first_provider}})
    expanded_checks: list[dict[str, Any]] = []
    url_backed_profile = any(rule.startswith("RULE-SET,") for rule in rules)
    if expanded.exists() and url_backed_profile:
        expanded_checks.append({
            "name": "Remote rule-set domain overlap review",
            "pass": True,
            "detail": {"status": "not-inspected", "reason": "The generated profile references URLs; this auditor does not download provider contents."},
        })
    elif expanded.exists():
        lines = expanded.read_text(encoding="utf-8", errors="replace").splitlines()
        line_positions: dict[tuple[str, str], list[int]] = defaultdict(list)
        for i, line in enumerate(lines):
            expanded_rule = line.lstrip("- ").strip()
            parsed = classify_line(expanded_rule)
            if parsed and parsed[0] in {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"}:
                fields = [part.strip() for part in expanded_rule.split(",")]
                target = fields[2] if len(fields) > 2 else ""
                line_positions[(parsed[1], target)].append(i)
        for conflict in config.get("parent_child_conflicts", []):
            child = conflict["child"].lower().rstrip(".")
            parent = conflict["parent"].lower().rstrip(".")
            targets = config.get("profile_updates", {}).get("file_targets", {})
            owner_decision = next((x for x in config.get("domain_ownership", [])
                                   if x["domain"].lower().rstrip(".") == child and x.get("owner_file")), None)
            child_target = conflict.get("child_target") or (owner_decision.get("target") if owner_decision else None) or targets.get(conflict.get("child_source", ""), "")
            parent_target = conflict.get("parent_target") or targets.get(conflict.get("parent_source", ""), "")
            cpos = min(line_positions.get((child, child_target), [10**18]))
            keyword_positions = [
                index for index, line in enumerate(lines)
                if (fields := [part.strip() for part in line.lstrip("- ").strip().split(",")])
                and fields[0] == "DOMAIN-KEYWORD"
                and len(fields) >= 3
                and fields[2] == child_target
                and fields[1].lower() in child
            ]
            if keyword_positions:
                cpos = min(cpos, min(keyword_positions))
            ppos = min(line_positions.get((parent, parent_target), [10**18]))
            expected = conflict.get("decision") == "ai-child-before-parent"
            expanded_checks.append({"name": f"{child} before {parent}",
                                    "pass": cpos < ppos if expected else True,
                                    "child_target": child_target, "parent_target": parent_target,
                                    "child_line": cpos + 1 if cpos < 10**18 else None,
                                    "child_covered_by_keyword": bool(keyword_positions),
                                    "parent_line": ppos + 1 if ppos < 10**18 else None})
        checks.extend(expanded_checks)
    status = "pass" if checks and all(c["pass"] for c in checks) else "fail"
    return {"status": status, "profile": profile_rel, "expanded_profile": expanded_rel,
            "checks": checks, "rule_provider_order": rules}


def render_priority_report(status: dict[str, Any], config: dict[str, Any]) -> str:
    lines = ["# AI priority review", "", f"Status: **{status['status'].upper()}**", "",
             "The rule sequence is read from the generated profile. The processor does not infer service precedence.", "",
             "Configured precedence:"]
    for item in config.get("rule_precedence", {}).get("ordered_blocks", []):
        lines.append(f"- priority {item['priority']}: {item['name']} — {item['reason']}")
    lines.extend(["", "## Checks", ""])
    for check in status.get("checks", []):
        mark = "PASS" if check["pass"] else "FAIL"
        lines.append(f"- **{mark}** {check['name']}: `{json.dumps(check.get('detail', {k:v for k,v in check.items() if k not in {'name','pass'}}), ensure_ascii=False)}`")
    lines.extend(["", "## Parent and child rule conflicts", ""])
    for conflict in config.get("parent_child_conflicts", []):
        lines.append(f"- `{conflict['child']}` is covered by `{conflict['parent']}`; {conflict.get('reason','')}")
    return "\n".join(lines) + "\n"


def generated_rules(config: dict[str, Any]) -> list[str]:
    items = []
    for group in ("keyword_rules", "suffix_rules", "cidr_rules"):
        for rule in config.get(group, []):
            if not rule.get("enabled", True):
                continue
            kind = rule["type"].upper()
            if kind not in {"DOMAIN-KEYWORD", "DOMAIN-SUFFIX", "DOMAIN", "IP-CIDR", "IP-CIDR6"}:
                raise RulesetError(f"Unsupported generated rule type: {kind}")
            if kind.startswith("IP-CIDR"):
                try:
                    network = ipaddress.ip_network(rule["value"], strict=False)
                except ValueError as exc:
                    raise RulesetError(f"Invalid configured CIDR {rule['value']}: {exc}") from exc
                if (kind == "IP-CIDR" and network.version != 4) or (kind == "IP-CIDR6" and network.version != 6):
                    raise RulesetError(f"CIDR family mismatch for {rule['value']}")
                value = str(network)
            else:
                value = rule["value"].lower().rstrip(".")
            items.append((int(rule["priority"]), int(rule.get("order", 0)),
                          f"{kind},{value},{rule['target']}" + (",no-resolve" if kind.startswith("IP-CIDR") and rule.get("no_resolve") else "")))
    items.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in items]


def compact_rule_lines(
    lines: list[str],
    target_for_path: str | None = None,
) -> tuple[list[str], dict[str, int]]:
    """Remove only target-equivalent duplicate and covered domain rules."""
    suffix_domains: dict[str, set[str]] = defaultdict(set)
    entries: list[tuple[int, str, str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    stats: Counter[str] = Counter()
    removed: set[int] = set()

    for index, line in enumerate(lines):
        value = line.strip()
        if value.startswith("- "):
            value = value[2:].strip()
        parsed = classify_line(value)
        if not parsed or parsed[0] not in {"DOMAIN", "DOMAIN-SUFFIX"}:
            continue
        parts = [part.strip() for part in value.split(",")]
        target = parts[2] if len(parts) >= 3 else target_for_path
        if not target:
            continue
        kind, domain = parsed
        extras = ",".join(parts[3:]) if len(parts) > 3 else ""
        rule_key = (kind, domain, target + "," + extras)
        if rule_key in seen:
            stats["duplicate"] += 1
            removed.add(index)
            continue
        seen.add(rule_key)
        entries.append((index, kind, domain, target))
        if kind == "DOMAIN-SUFFIX":
            suffix_domains[target].add(domain)

    for index, kind, domain, target in entries:
        labels = domain.split(".")
        covered = domain in suffix_domains[target] if kind == "DOMAIN" else False
        if not covered:
            covered = any(".".join(labels[index:]) in suffix_domains[target]
                          for index in range(1, len(labels)))
        if covered:
            stats["covered-descendant"] += 1
            removed.add(index)

    retained = [line for index, line in enumerate(lines) if index not in removed]
    return retained, dict(sorted(stats.items()))


def compact_ordered_rule_lines(
    lines: list[str],
) -> tuple[list[str], dict[str, int], dict[str, set[str]]]:
    """Drop domain rules made unreachable by earlier rules in the same ordered list."""
    exact_domains: dict[str, str] = {}
    suffix_domains: dict[str, str] = {}
    keywords: list[tuple[str, str]] = []
    stats: Counter[str] = Counter()
    removed_domains: dict[str, set[str]] = defaultdict(set)
    removed_indexes: set[int] = set()

    for index, line in enumerate(lines):
        value = line.strip()
        if value.startswith("- "):
            value = value[2:].strip()
        parts = [part.strip() for part in value.split(",")]
        if len(parts) < 3:
            continue
        kind, domain, target = parts[0], parts[1].lower().rstrip("."), parts[2]
        if kind == "DOMAIN-KEYWORD":
            keywords.append((domain, target))
            continue
        if kind not in {"DOMAIN", "DOMAIN-SUFFIX"}:
            continue

        reason = ""
        if kind == "DOMAIN" and domain in exact_domains:
            reason = "duplicate-exact"
        elif domain in suffix_domains:
            reason = "duplicate-suffix"
        else:
            labels = domain.split(".")
            if any(".".join(labels[offset:]) in suffix_domains for offset in range(1, len(labels))):
                reason = "covered-by-parent"
            elif any(keyword in domain for keyword, _ in keywords):
                reason = "covered-by-keyword"

        if reason:
            stats[reason] += 1
            removed_domains[target].add(domain)
            removed_indexes.add(index)
            continue
        if kind == "DOMAIN":
            exact_domains[domain] = target
        else:
            suffix_domains[domain] = target

    retained = [line for index, line in enumerate(lines) if index not in removed_indexes]
    return retained, dict(sorted(stats.items())), dict(removed_domains)


def domain_rule_counts(lines: list[str]) -> Counter[tuple[str, str, str]]:
    counts: Counter[tuple[str, str, str]] = Counter()
    for line in lines:
        value = line.strip()
        if value.startswith("- "):
            value = value[2:].strip()
        parts = [part.strip() for part in value.split(",")]
        if len(parts) >= 3 and parts[0] in {"DOMAIN", "DOMAIN-SUFFIX"}:
            counts[(parts[0], parts[2], parts[1].lower().rstrip("."))] += 1
    return counts


def _set_group_scalar(block: list[str], key: str, value: str) -> None:
    prefix = f"  {key}:"
    for index, line in enumerate(block):
        if line.startswith(prefix):
            block[index] = f"{prefix} {value}"
            return
    block.append(f"{prefix} {value}")


def _add_group_proxy(block: list[str], proxy: str) -> bool:
    if f"  - {proxy}" in block:
        return False
    proxies_index = next((index for index, line in enumerate(block) if line == "  proxies:"), None)
    if proxies_index is None:
        type_index = next((index for index, line in enumerate(block) if line.startswith("  type:")), 0)
        block.insert(type_index + 1, "  proxies:")
        block.insert(type_index + 2, f"  - {proxy}")
        return True
    insert_at = proxies_index + 1
    while insert_at < len(block) and block[insert_at].startswith("  - "):
        insert_at += 1
    block.insert(insert_at, f"  - {proxy}")
    return True


def transform_proxy_groups(lines: list[str], spec: dict[str, Any]) -> list[str]:
    """Apply explicit proxy-group changes without interpreting other YAML."""
    if not spec:
        return lines
    section_start = next((index for index, line in enumerate(lines) if line == "proxy-groups:"), None)
    if section_start is None:
        raise RulesetError("proxy-groups section not found")
    section_end = len(lines)
    for index in range(section_start + 1, len(lines)):
        line = lines[index]
        if line and not line.startswith((" ", "-")):
            section_end = index
            break

    group_starts = [index for index in range(section_start + 1, section_end) if lines[index].startswith("- name:")]
    blocks: list[list[str]] = []
    for number, group_start in enumerate(group_starts):
        group_end = group_starts[number + 1] if number + 1 < len(group_starts) else section_end
        blocks.append(lines[group_start:group_end])

    remove_groups = set(spec.get("remove_groups", []))
    add_proxies = {item["name"]: item.get("add", []) for item in spec.get("add_proxies", [])}
    regional = spec.get("regional", {})
    regional_names = set(regional.get("groups", []))
    regional_values = {key: str(value) for key, value in regional.items() if key != "groups"}
    node_exclusion = spec.get("node_name_exclusion")
    replaced_exclusions = spec.get("node_name_exclusion_replace", [])

    transformed: list[str] = []
    for block in blocks:
        name = block[0].split(":", 1)[1].strip()
        if name in remove_groups:
            continue
        for proxy in add_proxies.get(name, []):
            _add_group_proxy(block, proxy)
        if name in regional_names:
            for key, value in regional_values.items():
                _set_group_scalar(block, key, value)
            if node_exclusion:
                current = next((line.split(":", 1)[1].strip() for line in block
                                if line.startswith("  exclude-filter:")), "")
                for previous in replaced_exclusions:
                    current = current.replace(f"|{previous}|", "|")
                    current = current.replace(f"{previous}|", "")
                    current = current.replace(f"|{previous}", "")
                    if current == previous:
                        current = ""
                combined = current if node_exclusion in current else (f"{current}|{node_exclusion}" if current else node_exclusion)
                _set_group_scalar(block, "exclude-filter", combined)
        transformed.extend(block)

    return lines[:section_start + 1] + transformed + lines[section_end:]


def render_shadowrocket_rules(source_text: str, spec: dict[str, Any]) -> tuple[bytes, dict[str, Any]]:
    """Render a standalone Shadowrocket config from a configured source profile."""
    marker = spec.get("source_section_marker", "rules:")
    in_section = False
    source_rules: list[str] = []
    for raw in source_text.splitlines():
        if raw.strip() == marker:
            in_section = True
            continue
        if not in_section:
            continue
        if raw.strip() and not raw.lstrip().startswith(("- ", "#")):
            break
        if not raw.lstrip().startswith("- "):
            continue
        value = raw.lstrip()[2:].strip().strip(" '\"")
        if value and not value.startswith("#"):
            source_rules.append(value)
    if not in_section:
        raise RulesetError(f"Shadowrocket source section not found: {marker}")

    policies = spec.get("policy_map", {})
    supported = set(spec.get("supported_rule_types", []))
    ignored = spec.get("ignored_rule_types", {})
    match_type = spec.get("match_rule_type", "MATCH")
    fallback_type = spec.get("fallback_rule_type", "FINAL")
    rendered: list[str] = []
    skipped: Counter[str] = Counter()
    targets: set[str] = set()
    fallback_rule: str | None = None
    for rule in source_rules:
        parts = [part.strip() for part in rule.split(",")]
        kind = parts[0]
        if kind == match_type:
            if len(parts) != 2:
                raise RulesetError(f"Invalid configured fallback source rule: {rule}")
            policy = policies.get(parts[1])
            if not policy:
                raise RulesetError(f"No Shadowrocket policy mapping for fallback target: {parts[1]}")
            if fallback_rule is not None:
                raise RulesetError(f"Shadowrocket source must contain exactly one {match_type} fallback")
            fallback_rule = f"{fallback_type},{policy}"
            targets.add(policy)
            continue
        if kind in ignored:
            skipped[kind] += 1
            continue
        if kind not in supported:
            raise RulesetError(f"Unsupported Shadowrocket rule type without configured handling: {kind}")
        if len(parts) < 3:
            raise RulesetError(f"Invalid rule record for Shadowrocket export: {rule}")
        policy = policies.get(parts[2])
        if not policy:
            raise RulesetError(f"No Shadowrocket policy mapping for target: {parts[2]}")
        rendered.append(",".join([kind, parts[1], policy, *parts[3:]]))
        targets.add(policy)

    if fallback_rule is None:
        raise RulesetError(f"Shadowrocket source must end with exactly one {match_type} fallback")

    # Extra rules such as GEOIP,CN,DIRECT are explicit config data and are
    # inserted after the source rules, immediately before the final fallback.
    before_fallback = spec.get("rules_before_fallback", [])
    for rule in before_fallback:
        parts = [part.strip() for part in rule.split(",")]
        if len(parts) < 3 or parts[0] not in supported:
            raise RulesetError(f"Invalid configured Shadowrocket rule: {rule}")
        policy = parts[2]
        if policy not in {"DIRECT", "PROXY", "REJECT"} and policy not in set(policies.values()):
            raise RulesetError(f"No Shadowrocket policy mapping for configured rule target: {policy}")
        rendered.append(rule)
        targets.add(policy)
    rendered.append(fallback_rule)
    targets.add(fallback_rule.split(",", 1)[1])

    builtins = set(spec.get("builtin_policies", ["DIRECT", "PROXY", "REJECT"]))
    standalone = spec.get("format") == "standalone"
    group_spec = spec.get("proxy_group_template", {}) if standalone else {}
    custom_policies = sorted(targets - builtins, key=str.casefold) if standalone else []
    group_lines: list[str] = []
    group_defaults: dict[str, str | None] = {}
    if custom_policies and not group_spec:
        raise RulesetError("Custom Shadowrocket policies require proxy_group_template")
    if group_spec:
        if not isinstance(group_spec, dict):
            raise RulesetError("Shadowrocket proxy_group_template must be an object")
        overrides = spec.get("proxy_group_overrides", {})
        if not isinstance(overrides, dict) or set(overrides) - set(custom_policies):
            raise RulesetError("Shadowrocket proxy group overrides must refer to a used custom policy")
        for policy in custom_policies:
            if any(ch in policy for ch in ",=\r\n"):
                raise RulesetError(f"Invalid Shadowrocket proxy policy name: {policy!r}")
            override = overrides.get(policy, {})
            if not isinstance(override, dict):
                raise RulesetError(f"Shadowrocket proxy group override must be an object for {policy}")
            settings = {**group_spec, **override}
            group_type = settings.get("type", "select")
            members = settings.get("members", ["PROXY", "DIRECT"])
            default_index = settings.get("default_index", 0)
            if not isinstance(group_type, str) or not group_type or any(ch in group_type for ch in ",=\r\n"):
                raise RulesetError(f"Invalid Shadowrocket proxy group type for {policy}")
            if not isinstance(members, list) or not members:
                raise RulesetError(f"Shadowrocket proxy group members must be a non-empty list for {policy}")
            for member in members:
                if not isinstance(member, str) or not member or any(ch in member for ch in ",=\r\n"):
                    raise RulesetError(f"Invalid Shadowrocket proxy group member: {member!r}")
            if default_index is not None and (type(default_index) is not int or not 0 <= default_index < len(members)):
                raise RulesetError(f"Shadowrocket proxy group default_index is out of range for {policy}")
            fields = [policy, group_type, *members]
            if default_index is not None:
                fields.append(f"select={default_index}")
            group_lines.append("=".join(fields[:1]) + "=" + ",".join(fields[1:]))
            group_defaults[policy] = members[default_index] if default_index is not None else None

    if standalone:
        general_settings = spec.get("general_settings", [])
        mitm_settings = spec.get("mitm_settings", ["enable = false"])
        for section_name, settings in (("general_settings", general_settings), ("mitm_settings", mitm_settings)):
            if not isinstance(settings, list) or any(not isinstance(line, str) or "\n" in line or "\r" in line for line in settings):
                raise RulesetError(f"{section_name} must be a list of single-line strings")
        general_header = spec.get("general_section_header", "[General]")
        proxy_header = spec.get("proxy_section_header", "[Proxy]")
        group_header = spec.get("proxy_group_header", "[Proxy Group]")
        rule_header = spec.get("section_header", "[Rule]")
        mitm_header = spec.get("mitm_section_header", "[MITM]")
        output = [
            "# Generated by ruleset_manager.py; import as a Shadowrocket configuration.",
            f"# Source: {spec.get('source_profile', '')}",
            "",
            general_header,
            *general_settings,
            "",
            proxy_header,
            "# Add proxy nodes in Shadowrocket or load them from a subscription.",
            "",
            group_header,
            *group_lines,
            "",
            rule_header,
            *rendered,
            "",
            mitm_header,
            *mitm_settings,
        ]
    else:
        output = [
            "# Generated by ruleset_manager.py; merge this rule section into an editable Shadowrocket config.",
            f"# Source: {spec.get('source_profile', '')}",
            spec.get("section_header", "[Rule]"),
            *rendered,
        ]
    metadata = {
        "source_profile": spec.get("source_profile"),
        "output_path": spec.get("output_path"),
        "source_rules": len(source_rules),
        "rules_written": len(rendered),
        "proxy_groups_written": len(group_lines),
        "proxy_group_defaults": group_defaults,
        "fallback_rule": fallback_rule,
        "rules_before_fallback": before_fallback,
        "skipped_by_type": dict(sorted(skipped.items())),
        "policies_used": sorted(targets),
    }
    return ("\n".join(output) + "\n").encode("utf-8"), metadata


def edit_profile_text(root: Path, config: dict[str, Any]) -> dict[str, bytes]:
    """Apply only explicit profile edits supplied by config.json.

    The function knows how to edit the generated provider/rule list format. It
    does not select providers, targets, or precedence; every such value is in
    profile_updates.
    """
    spec = config.get("profile_updates")
    if not spec or not spec.get("enabled", False):
        return {}
    out: dict[str, bytes] = {}
    provider_rel = spec["provider_profile"]
    provider_path = safe_path(root, provider_rel)
    lines = provider_path.read_text(encoding="utf-8").splitlines()
    remove_keys = set(spec.get("remove_provider_keys", []))
    start = next((i for i, line in enumerate(lines) if line == "rule-providers:"), None)
    provider_end = next((i for i, line in enumerate(lines) if i > (start or -1) and line == "proxy-groups:"), None)
    if start is None or provider_end is None:
        raise RulesetError(f"Profile provider sections not found in {provider_rel}")
    block_starts = []
    for i in range(start + 1, provider_end):
        if lines[i].startswith("  ") and not lines[i].startswith("    ") and lines[i].rstrip().endswith(":"):
            block_starts.append((i, lines[i].strip()[:-1]))
    blocks: dict[str, list[str]] = {}
    for n, (block_start, key) in enumerate(block_starts):
        block_end = block_starts[n + 1][0] if n + 1 < len(block_starts) else provider_end
        blocks[key] = lines[block_start:block_end]
    kept_provider_lines = lines[:start + 1]
    inserted = set()
    for key, block in blocks.items():
        if key in remove_keys:
            continue
        kept_provider_lines.extend(block)
        if key in spec.get("insert_providers_after", {}):
            for provider in spec["insert_providers_after"][key]:
                kept_provider_lines.extend(provider_block(provider))
                inserted.add(provider["key"])
    for provider in spec.get("add_providers", []):
        if provider["key"] not in inserted and provider["key"] not in blocks:
            anchor = provider.get("insert_after")
            if not anchor or anchor not in blocks:
                raise RulesetError(f"Missing provider insertion anchor: {anchor}")
            # Rebuild the provider section with the new block after its anchor.
            rebuilt = lines[:start + 1]
            for key, block in blocks.items():
                if key in remove_keys:
                    continue
                rebuilt.extend(block)
                if key == anchor:
                    rebuilt.extend(provider_block(provider))
            kept_provider_lines = rebuilt
            break
    new_provider_lines = kept_provider_lines + lines[provider_end:]

    # Replace the AI keyword block and explicitly selected rule-provider entries.
    rule_start = next((i for i, line in enumerate(new_provider_lines) if line == "prepend-rules:"), None)
    if rule_start is None:
        raise RulesetError(f"prepend-rules not found in {provider_rel}")
    rule_indent = None
    for candidate in new_provider_lines[rule_start + 1:]:
        if candidate.strip():
            if candidate.lstrip().startswith("- "):
                rule_indent = len(candidate) - len(candidate.lstrip())
            break
    if rule_indent is None:
        raise RulesetError(f"No list items found under prepend-rules in {provider_rel}")
    list_prefix = " " * rule_indent + "- "
    keyword_targets = set(config.get("rule_precedence", {}).get("ai_targets", []))
    additions_by_anchor: dict[str, list[str]] = defaultdict(list)
    for item in spec.get("add_prepend_rules", []):
        additions_by_anchor[item["insert_after"]].append(item["rule"])
    result = new_provider_lines[:rule_start + 1]
    in_rules = True
    existing_prepend_values: set[str] = set()
    for candidate in new_provider_lines[rule_start + 1:]:
        candidate_indent = len(candidate) - len(candidate.lstrip())
        if not candidate.strip() or candidate_indent != rule_indent or not candidate.lstrip().startswith("- "):
            break
        existing_prepend_values.add(candidate.strip()[2:].strip(" '\""))
    for line in new_provider_lines[rule_start + 1:]:
        line_indent = len(line) - len(line.lstrip())
        if not line.strip() or line_indent != rule_indent or not line.lstrip().startswith("- "):
            in_rules = False
        if in_rules:
            value = line.strip()[2:].strip(" '\"")
            existing_prepend_values.add(value)
            provider = value.split(",", 2)[1] if value.startswith("RULE-SET,") else None
            if provider in remove_keys:
                continue
            if value.startswith("DOMAIN-KEYWORD,") and any(value.endswith("," + target) for target in keyword_targets):
                continue
            result.append(line)
            if value.startswith("RULE-SET,"):
                for addition in additions_by_anchor.get(value, []):
                    if addition not in existing_prepend_values:
                        result.append(list_prefix + addition)
                        existing_prepend_values.add(addition)
        else:
            result.append(line)
    new_provider_lines = result
    # Place the configured keyword list after the reject rule, before every provider.
    reject_line = next((i for i, line in enumerate(new_provider_lines) if line.strip() == "- RULE-SET,reject,REJECT"), None)
    if reject_line is None:
        raise RulesetError(f"Reject rule anchor not found in {provider_rel}")
    keyword_lines = [list_prefix + rule for rule in configured_keyword_rules(config)]
    new_provider_lines[reject_line + 1:reject_line + 1] = keyword_lines
    new_provider_lines = transform_proxy_groups(new_provider_lines, spec.get("proxy_groups", {}))
    out[provider_rel] = ("\n".join(new_provider_lines) + "\n").encode("utf-8")

    expanded_rel = spec["expanded_profile"]
    expanded_path = safe_path(root, expanded_rel)
    expanded = expanded_path.read_text(encoding="utf-8").splitlines()
    # Remove one concrete expanded rule for every source record explicitly moved out.
    counts: Counter[str] = Counter()
    targets = spec.get("file_targets", {})
    for decision in config.get("domain_ownership", []):
        domain = decision["domain"].lower().rstrip(".")
        for source in decision.get("remove_from", []):
            target = targets.get(source)
            source_path = safe_path(root, source)
            source_contains_domain = False
            if source_path.is_file():
                for raw in read_lines(source_path):
                    parsed = classify_line(raw)
                    if parsed and parsed[0] in {"DOMAIN", "DOMAIN-SUFFIX"} and parsed[1].lower().rstrip(".") == domain:
                        source_contains_domain = True
                        break
            if target and source_contains_domain:
                counts[f"- DOMAIN-SUFFIX,{domain},{target}"] += 1
    retained = []
    for line in expanded:
        if line in counts and counts[line] > 0:
            counts[line] -= 1
            continue
        retained.append(line)
    missing_profile_rows = {line: count for line, count in counts.items() if count > 0}
    if missing_profile_rows:
        raise RulesetError("Configured source rows were not found in expanded profile: " + json.dumps(missing_profile_rows, ensure_ascii=False))
    moved_domains: dict[str, set[str]] = defaultdict(set)
    for move in config.get("source_moves", []):
        old_target = move.get("old_target")
        if not old_target:
            continue
        source_path = safe_path(root, move["source"])
        if not source_path.is_file():
            continue
        for raw in read_lines(source_path):
            parsed = classify_line(raw)
            if parsed and parsed[0] in {"DOMAIN", "DOMAIN-SUFFIX"}:
                moved_domains[old_target].add(parsed[1])
    if moved_domains:
        retained = [
            line for line in retained
            if not (
                line.lstrip().startswith("- ")
                and len(parts := [part.strip() for part in line.strip()[2:].split(",")]) >= 3
                and parts[2] in moved_domains
                and parts[1].lower().rstrip(".") in moved_domains[parts[2]]
            )
        ]
    expanded_rule_removals = config.get("profile_updates", {}).get("remove_expanded_rules", [])
    filtered = []
    for line in retained:
        value = line.strip()[2:].strip(" '\"") if line.lstrip().startswith("- ") else ""
        parts = [part.strip() for part in value.split(",")]
        if len(parts) >= 3 and any(parts[0] in item.get("types", []) and parts[2] == item["target"]
                                   for item in expanded_rule_removals):
            continue
        filtered.append(line)
    retained = filtered
    # Drop all previous AI keyword rows at their current location, then insert the configured set there.
    first_keyword = next((i for i, line in enumerate(retained) if line.startswith("- DOMAIN-KEYWORD,")), None)
    retained = [line for line in retained if not (line.startswith("- DOMAIN-KEYWORD,") and any(line.endswith("," + t) for t in keyword_targets))]
    if first_keyword is not None:
        # The anchor was inside the removed keyword block; placing at its former index keeps it after reject.
        index = min(first_keyword, len(retained))
    else:
        raise RulesetError(f"No AI keyword anchor found in {expanded_rel}")
    retained[index:index] = ["- " + rule for rule in configured_keyword_rules(config)]
    # Configured domain ownership transfers (for example Microsoft Copilot) enter before direct rules.
    additions = []
    for decision in config.get("domain_ownership", []):
        if not decision.get("write_owner") or decision.get("decision") == "review":
            continue
        owner = decision.get("owner_file")
        if owner and owner.startswith("AI/"):
            target = decision.get("target")
            if target:
                additions.append(f"- DOMAIN-SUFFIX,{decision['domain']},{target}")
    anchor = spec.get("expanded_ai_insert_before")
    try:
        insert_at = retained.index(anchor)
    except ValueError:
        insert_at = next((index for index, line in enumerate(retained)
                          if line.startswith("- DOMAIN") and line.endswith(",DIRECT")), -1)
        if insert_at < 0:
            raise RulesetError(f"Expanded-profile AI insertion anchor missing: {anchor}")
    for rule in additions:
        if rule not in retained:
            retained.insert(insert_at, rule)
            insert_at += 1
    if spec.get("compact_profile_rules", False):
        rules_start = next((index for index, line in enumerate(retained) if line == "rules:"), None)
        if rules_start is None:
            raise RulesetError(f"rules section not found in {expanded_rel}")
        rules_end = len(retained)
        for index in range(rules_start + 1, len(retained)):
            if retained[index] and not retained[index].startswith((" ", "-")):
                rules_end = index
                break
        compacted, _ = compact_rule_lines(retained[rules_start + 1:rules_end])
        if spec.get("compact_ordered_domain_rules", False):
            compacted, _, _ = compact_ordered_rule_lines(compacted)
        retained[rules_start + 1:rules_end] = compacted
    retained = transform_proxy_groups(retained, spec.get("proxy_groups", {}))
    out[expanded_rel] = ("\n".join(retained) + "\n").encode("utf-8")
    return out


def provider_block(provider: dict[str, Any]) -> list[str]:
    key = provider["key"]
    source = provider["source"]
    url = provider["url_template"].format(source=source)
    return [f"  {key}:", "    type: http", f"    behavior: {provider['behavior']}",
            f"    format: {provider.get('format', 'text')}", f"    url: {url}",
            f"    path: {provider['local_path_template'].format(key=key)}",
            f"    interval: {int(provider.get('interval', 86400))}"]


def configured_keyword_rules(config: dict[str, Any]) -> list[str]:
    rules = []
    for item in config.get("keyword_rules", []):
        if item.get("enabled", True):
            rules.append(f"DOMAIN-KEYWORD,{item['value']},{item['target']}")
    return rules


def normalized_match(line: str) -> str | None:
    parsed = classify_line(line)
    if not parsed or parsed[0] in {"IP-CIDR", "IP-CIDR6", "INVALID-CIDR", "PROCESS-NAME"}:
        return None
    return parsed[1]


def build_changes(root: Path, config: dict[str, Any]) -> tuple[dict[str, bytes | None], list[dict[str, Any]]]:
    changes: dict[str, bytes | None] = {}
    ops: list[dict[str, Any]] = []

    def get_lines(rel: str) -> list[str]:
        if rel in changes:
            data = changes[rel]
            return data.decode("utf-8").splitlines() if data is not None else []
        path = safe_path(root, rel)
        return read_lines(path) if path.exists() else []

    def set_lines(rel: str, lines: list[str]) -> None:
        # Preserve the source convention while ensuring stable newline endings.
        changes[rel] = ("\n".join(lines).rstrip("\n") + "\n").encode("utf-8") if lines else b""

    def add_unique(rel: str, content: str) -> bool:
        lines = get_lines(rel)
        key = normalized_match(content)
        existing = {normalized_match(line) for line in lines if normalized_match(line)}
        if key and key in existing:
            return False
        if content not in lines:
            lines.append(content)
            set_lines(rel, lines)
            return True
        return False

    # All ownership and conflict decisions are explicit in config.
    for decision in config.get("domain_ownership", []):
        domain = decision["domain"].lower().rstrip(".")
        owner_file = decision.get("owner_file")
        for source in decision.get("remove_from", []):
            lines = get_lines(source)
            kept = [line for line in lines if normalized_match(line) != domain]
            if len(kept) != len(lines):
                set_lines(source, kept)
                ops.append({"action": "remove-duplicate", "domain": domain, "source": source,
                            "owner": owner_file or decision.get("owner_category", "configured owner"),
                            "reason": decision.get("reason", "")})
        if owner_file and decision.get("write_owner", False):
            record = decision.get("owner_record", domain)
            if add_unique(owner_file, record):
                ops.append({"action": "assign-record", "domain": domain, "target": owner_file,
                            "reason": decision.get("reason", "")})

    # Exact per-line review mapping. Unmapped lines remain in their review file.
    mappings = {(m["source"], int(m["line"])): m for m in config.get("review_merge_map", [])}
    review_dir = config.get("review", {}).get("directory", "review")
    for source_path in iter_text_files(safe_path(root, review_dir)):
        source = source_path.relative_to(root).as_posix()
        lines = get_lines(source)
        retained: list[str] = []
        for line_no, raw in enumerate(lines, start=1):
            mapping = mappings.get((source, line_no))
            if not raw.strip() or raw.lstrip().startswith("#") or not mapping:
                retained.append(raw)
                continue
            target = mapping["target"]
            if target.startswith(review_dir + "/") or target == review_dir:
                raise RulesetError(f"Review target must be outside review: {target}")
            if add_unique(target, raw.strip()):
                ops.append({"action": "review-merge", "source": source, "line": line_no,
                            "target": target, "reason": mapping.get("reason", "")})
            else:
                ops.append({"action": "review-duplicate", "source": source, "line": line_no,
                            "target": target, "reason": mapping.get("reason", "")})
            if mapping.get("consume_source", False):
                continue
            retained.append(raw)
        if retained != lines:
            set_lines(source, retained)

    # Configured source integrations; records preserve their types unless a
    # configured rewrite_type explicitly says otherwise.
    for integration in config.get("integrations", []):
        target = integration["target"]
        seen = {normalized_match(line) or line.strip().lower() for line in get_lines(target)}
        added = 0
        for source in integration.get("sources", []):
            source_path = safe_path(root, source)
            if not source_path.exists():
                continue
            for raw in read_lines(source_path):
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                parsed = classify_line(line)
                if "," not in line and parsed:
                    converters = integration.get("converters_by_source", {}).get(source, {})
                    specific_template = converters.get(parsed[0])
                    template = specific_template or converters.get("plain")
                    if template:
                        conversion_value = parsed[1] if specific_template else line
                        line = template.format(value=conversion_value)
                        parsed = classify_line(line)
                if integration.get("required_type") and parsed and parsed[0] not in integration["required_type"]:
                    raise RulesetError(f"{source}: unexpected {parsed[0]} record; CIDR/domain type is not coerced")
                key = normalized_match(line) or line.lower()
                if key not in seen:
                    current = get_lines(target)
                    current.append(line)
                    set_lines(target, current)
                    seen.add(key)
                    added += 1
        if added:
            ops.append({"action": "integrate", "name": integration["name"], "target": target, "added": added})

    # Explicit source moves relocate records before compaction and profile export.
    for move in config.get("source_moves", []):
        source = move["source"]
        target = move["target"]
        source_lines = get_lines(source)
        if not source_lines:
            continue
        target_lines = get_lines(target)
        merged = list(target_lines)
        moved = 0
        for line in source_lines:
            if line not in merged:
                merged.append(line)
                moved += 1
        set_lines(target, merged)
        changes[source] = None
        ops.append({"action": "move-source", "source": source, "target": target,
                    "records": len(source_lines), "added": moved,
                    "reason": move.get("reason", "Configured source category move")})

    for removal in config.get("source_removals", []):
        rel = removal["path"]
        if safe_path(root, rel).exists():
            changes[rel] = None
            ops.append({"action": "remove-source", "path": rel,
                        "reason": removal.get("reason", "Remove configured unused source")})

    compaction = config.get("rule_compaction", {})
    if compaction.get("enabled", False):
        compact_paths: set[str] = set()
        for rel_root in compaction.get("path_roots", []):
            base = safe_path(root, rel_root)
            for path in iter_text_files(base):
                compact_paths.add(path.relative_to(root).as_posix())
        file_targets = config.get("profile_updates", {}).get("file_targets", {})
        ordered_spec = config.get("profile_updates", {})
        if ordered_spec.get("compact_ordered_domain_rules", False):
            expanded_rel = ordered_spec["expanded_profile"]
            expanded_lines = read_lines(safe_path(root, expanded_rel))
            rules_start = expanded_lines.index("rules:") if "rules:" in expanded_lines else -1
            if rules_start < 0:
                raise RulesetError(f"rules section not found in {expanded_rel}")
            original_rules = expanded_lines[rules_start + 1:]
            compacted_rules, ordered_removed, _ = compact_ordered_rule_lines(original_rules)
            if ordered_removed:
                remaining = domain_rule_counts(original_rules) - domain_rule_counts(compacted_rules)
                source_removed = 0
                for rel in sorted(compact_paths, reverse=True):
                    target = file_targets.get(rel)
                    if not target or not any(key[1] == target for key in remaining):
                        continue
                    lines = get_lines(rel)
                    retained = []
                    removed_count = 0
                    for line in lines:
                        parsed = classify_line(line)
                        key = (parsed[0], target, parsed[1]) if parsed else None
                        if (key and parsed[0] in {"DOMAIN", "DOMAIN-SUFFIX"}
                                and remaining[key] > 0):
                            removed_count += 1
                            remaining[key] -= 1
                            continue
                        retained.append(line)
                    if removed_count:
                        set_lines(rel, retained)
                        source_removed += removed_count
                ops.append({"action": "compact-ordered-rules", "path": expanded_rel,
                            "removed": sum(ordered_removed.values()),
                            "removed_by_reason": ordered_removed,
                            "source_records_removed": source_removed,
                            "reason": "Remove later domain rules made unreachable by earlier exact, suffix, parent, or keyword rules."})
        for rel in sorted(compact_paths):
            lines = get_lines(rel)
            compacted, removed = compact_rule_lines(lines, file_targets.get(rel))
            if compacted != lines:
                set_lines(rel, compacted)
                ops.append({"action": "compact-rules", "path": rel,
                            "records_before": len(lines), "records_after": len(compacted),
                            "removed": len(lines) - len(compacted), "removed_by_reason": removed,
                            "reason": "Remove target-equivalent duplicates and descendant suffixes already covered by a parent suffix."})

    generated_path = config.get("generated_rules", {}).get("path")
    if generated_path:
        block = config.get("generated_rules", {})
        lines = ["# Generated from config.json; edit semantic inputs in config.json."]
        lines.extend(generated_rules(config))
        rendered = "\n".join(lines) + "\n"
        before = safe_path(root, generated_path).read_text(encoding="utf-8") if safe_path(root, generated_path).exists() else None
        if before != rendered:
            changes[generated_path] = rendered.encode("utf-8")
            ops.append({"action": "generate-rules", "target": generated_path, "records": len(lines) - 1})

    # Only data paths listed in cleanup.scope_roots are eligible for cleanup;
    # project metadata and profiles are never inferred as disposable.
    cleanup = config.get("cleanup", {})
    if cleanup.get("empty_file_cleanup", {}).get("enabled", False):
        preserve = set(cleanup.get("empty_file_cleanup", {}).get("preserve_paths", []))
        for dirname in cleanup.get("empty_file_cleanup", {}).get("directories", config["scope"]["whitelist_dirs"]):
            base = safe_path(root, dirname)
            for path in iter_text_files(base):
                rel = path.relative_to(root).as_posix()
                if rel in preserve or rel in changes:
                    continue
                current = get_lines(rel)
                if not current:
                    changes[rel] = None
                    ops.append({"action": "delete-empty", "path": rel})

    if cleanup.get("whitelist_cleanup", {}).get("enabled", False):
        allowed = set(cleanup["whitelist_cleanup"].get("whitelist_dirs", []))
        protected = set(cleanup["whitelist_cleanup"].get("protected_top_level", []))
        for child in sorted(root.iterdir()):
            rel = child.relative_to(root).as_posix()
            if rel in allowed or rel in protected or rel.startswith(".") or rel in changes:
                continue
            if child.is_dir() or child.is_file():
                changes[rel] = None
                ops.append({"action": "delete-outside-whitelist", "path": rel})
    profile_changes = edit_profile_text(root, config)
    for rel, data in profile_changes.items():
        before = safe_path(root, rel).read_bytes()
        if before != data:
            changes[rel] = data
            ops.append({"action": "update-profile-order", "target": rel,
                        "records_before": sum(1 for line in before.decode("utf-8").splitlines() if line.startswith("- ")),
                        "records_after": sum(1 for line in data.decode("utf-8").splitlines() if line.startswith("- ")),
                        "reason": "Apply explicit provider removals, AI provider move, proxy-group policy, keyword rules, and safe rule compaction from config.json."})
    shadowrocket_spec = config.get("shadowrocket_export", {})
    if shadowrocket_spec.get("enabled", False):
        source_rel = shadowrocket_spec["source_profile"]
        source_data = profile_changes.get(source_rel)
        if source_data is None:
            source_path = safe_path(root, source_rel)
            if not source_path.is_file():
                raise RulesetError(f"Shadowrocket source profile not found: {source_rel}")
            source_data = source_path.read_bytes()
        rendered, metadata = render_shadowrocket_rules(source_data.decode("utf-8"), shadowrocket_spec)
        output_rel = shadowrocket_spec["output_path"]
        report_rel = shadowrocket_spec["report_path"]
        report_data = (json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        outputs = {output_rel: rendered, report_rel: report_data}
        changed_outputs = []
        for rel, data in outputs.items():
            path = safe_path(root, rel)
            before = path.read_bytes() if path.is_file() and not path.is_symlink() else None
            if before != data:
                changes[rel] = data
                changed_outputs.append(rel)
        if changed_outputs:
            ops.append({"action": "generate-shadowrocket-rules", "target": output_rel,
                        "rules_written": metadata["rules_written"],
                        "skipped_by_type": metadata["skipped_by_type"],
                        "report": report_rel})
    return changes, ops


def render_plan(root: Path, config: dict[str, Any], changes: dict[str, bytes | None], ops: list[dict[str, Any]]) -> dict[str, Any]:
    plan_items = []
    for rel, data in sorted(changes.items()):
        path = safe_path(root, rel)
        before = path.read_bytes() if path.is_file() and not path.is_symlink() else None
        plan_items.append({"path": rel, "operation": "delete" if data is None else ("create" if before is None else "write"),
                           "before_sha256": sha256(before) if before is not None else None,
                           "after_sha256": sha256(data) if data is not None else None,
                           "before_bytes": len(before) if before is not None else 0,
                           "after_bytes": len(data) if data is not None else 0})
    return {"generated_utc": datetime.now(timezone.utc).isoformat(), "tool_version": VERSION,
            "root": str(root), "mode": "DRY-RUN", "changes": plan_items, "operations": ops}


def backup_and_apply(root: Path, backup_base: Path, changes: dict[str, bytes | None]) -> Path:
    backup_dir = backup_base / utc_stamp()
    backup_dir.mkdir(parents=True, exist_ok=False)
    manifest = {"created_utc": datetime.now(timezone.utc).isoformat(), "root": str(root), "entries": []}
    for rel, new_data in sorted(changes.items()):
        target = safe_path(root, rel)
        exists = target.exists() or target.is_symlink()
        entry = {"path": rel, "existed": exists, "sha256": None, "backup": None, "kind": None}
        if exists:
            if target.is_symlink():
                raise RulesetError(f"Refusing to modify symlink: {rel}")
            if target.is_file():
                old_data = target.read_bytes()
                entry["sha256"] = sha256(old_data)
                backup_path = backup_dir / "files" / rel
                backup_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, backup_path)
                entry["backup"] = backup_path.relative_to(backup_dir).as_posix()
                entry["kind"] = "file"
            elif target.is_dir():
                backup_path = backup_dir / "directories" / rel
                backup_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(target, backup_path, symlinks=True)
                entry["backup"] = backup_path.relative_to(backup_dir).as_posix()
                entry["kind"] = "directory"
        manifest["entries"].append(entry)
    (backup_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        for rel, new_data in sorted(changes.items()):
            target = safe_path(root, rel)
            if new_data is None:
                if target.is_dir():
                    shutil.rmtree(target)
                elif target.exists() or target.is_symlink():
                    target.unlink()
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                temp = target.with_name(target.name + ".ruleset-tmp")
                temp.write_bytes(new_data)
                os.replace(temp, target)
    except Exception:
        restore_backup(root, backup_dir)
        raise
    return backup_dir


def restore_backup(root: Path, backup_dir: Path) -> None:
    manifest_path = backup_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in reversed(manifest["entries"]):
        target = safe_path(root, entry["path"])
        if not entry["existed"]:
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists() or target.is_symlink():
                target.unlink()
            continue
        backup_rel = entry.get("backup")
        if backup_rel and entry.get("kind") == "directory":
            source = backup_dir / backup_rel
            if target.exists() and target.is_dir():
                shutil.rmtree(target)
            elif target.exists() or target.is_symlink():
                target.unlink()
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source, target, symlinks=True)
        elif backup_rel:
            source = backup_dir / backup_rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)


def write_bytes_atomic(path: Path, data: bytes) -> None:
    """Write one generated artifact atomically, keeping readers off partial files."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.{utc_stamp()}.tmp")
    try:
        with temporary.open("wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except OSError as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise RulesetError(f"Cannot write generated file {path}: {exc}") from exc


def export_shadowrocket(root: Path, spec: dict[str, Any]) -> dict[str, Any]:
    """Generate only the configured Shadowrocket profile and its count report."""
    if not spec.get("enabled", False):
        raise RulesetError("Shadowrocket export is disabled in config")
    source_rel = spec.get("source_profile")
    output_rel = spec.get("output_path")
    report_rel = spec.get("report_path")
    if not source_rel or not output_rel or not report_rel:
        raise RulesetError("Shadowrocket export requires source_profile, output_path, and report_path")
    if len({source_rel, output_rel, report_rel}) != 3:
        raise RulesetError("Shadowrocket source, output, and report paths must be distinct")
    source_path = safe_path(root, source_rel)
    if not source_path.is_file():
        raise RulesetError(f"Shadowrocket source profile not found: {source_rel}")
    try:
        source_text = source_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RulesetError(f"Cannot read Shadowrocket source profile {source_rel}: {exc}") from exc
    rendered, metadata = render_shadowrocket_rules(source_text, spec)
    report = (json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    output_path = safe_path(root, output_rel)
    report_path = safe_path(root, report_rel)
    write_bytes_atomic(output_path, rendered)
    write_bytes_atomic(report_path, report)
    return metadata


def render_change_report(plan: dict[str, Any], backup: str | None = None) -> str:
    mode = plan["mode"]
    lines = ["# Ruleset Change Report", "", f"- Mode: **{mode}**",
             f"- Generated: `{plan['generated_utc']}`", f"- Tool: `ruleset_manager.py` {VERSION}",
             f"- Root: `{plan['root']}`", f"- Backup: `{backup or 'not created (dry-run)'}`", "",
             "## Summary", "", "| Operation | Count |", "|---|---:|"]
    counts = Counter(op["action"] for op in plan["operations"])
    for key, count in sorted(counts.items()):
        lines.append(f"| {key} | {count} |")
    lines += ["", "## File changes", "", "| Path | Action | Before bytes | After bytes |", "|---|---|---:|---:|"]
    for item in plan["changes"]:
        lines.append(f"| `{item['path']}` | {item['operation']} | {item['before_bytes']} | {item['after_bytes']} |")
    lines += ["", "## Semantic decision trail", ""]
    for op in plan["operations"]:
        detail = op.get("domain", op.get("path", op.get("target", "")))
        lines.append(f"- `{op['action']}` `{detail}` — {op.get('reason','')}")
    lines.append("")
    return "\n".join(lines)


def write_run_outputs(root: Path, report_dir: Path, plan: dict[str, Any], backup: str | None) -> None:
    report_dir.mkdir(parents=True, exist_ok=True)
    report = render_change_report(plan, backup)
    (report_dir / "latest-plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (report_dir / "latest-change-report.md").write_text(report, encoding="utf-8")
    log_dir = report_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_name = f"run-{utc_stamp()}.jsonl"
    with (log_dir / log_name).open("w", encoding="utf-8") as handle:
        for op in plan["operations"]:
            handle.write(json.dumps({"timestamp": datetime.now(timezone.utc).isoformat(), "mode": plan["mode"], **op}, ensure_ascii=False) + "\n")


def verify(root: Path, config: dict[str, Any]) -> tuple[bool, list[str]]:
    issues: list[str] = []
    rows, summary = rule_inventory(root, config)
    exclusive = set(config["scope"]["exclusive_categories"])
    for domain, refs in summary["duplicates"].items():
        active_refs = [r for r in refs if r["category"] in exclusive]
        cats = {r["category"] for r in active_refs}
        if len(active_refs) > 1:
            issues.append(f"exclusive-category duplicate: {domain} in {', '.join(sorted(cats))} ({len(active_refs)} records)")
    ai_inventory = set()
    for row in rows:
        if row["path"].startswith("AI/") and row["kind"] in {"DOMAIN", "DOMAIN-SUFFIX"}:
            ai_inventory.add(row["value"])
    for domain in ai_inventory:
        for row in rows:
            if row["value"] == domain and row["kind"] in {"DOMAIN", "DOMAIN-SUFFIX"} and not row["path"].startswith("AI/") and row["category"] in exclusive:
                issues.append(f"AI domain appears outside AI/: {domain} in {row['path']}")
    for path in config.get("verification", {}).get("required_files", []):
        if not safe_path(root, path).exists():
            issues.append(f"required file missing: {path}")
    profile_spec = config.get("profile_updates", {})
    if profile_spec.get("enabled", False):
        provider_rel = profile_spec.get("provider_profile")
        provider_path = safe_path(root, provider_rel) if provider_rel else None
        if provider_path and provider_path.is_file():
            provider_lines = read_lines(provider_path)
            for key in profile_spec.get("remove_provider_keys", []):
                if any(line == f"  {key}:" or line.startswith(f"- RULE-SET,{key},") for line in provider_lines):
                    issues.append(f"configured removed provider remains in profile: {key}")
        expanded_rel = profile_spec.get("expanded_profile")
        expanded_path = safe_path(root, expanded_rel) if expanded_rel else None
        if expanded_path and expanded_path.is_file():
            for line in read_lines(expanded_path):
                value = line.strip()[2:].strip(" '\"") if line.lstrip().startswith("- ") else ""
                parts = [part.strip() for part in value.split(",")]
                if len(parts) >= 3 and any(parts[0] in item.get("types", []) and parts[2] == item["target"]
                                           for item in profile_spec.get("remove_expanded_rules", [])):
                    issues.append(f"configured expanded-profile rule remains: {line.strip()}")
        group_spec = profile_spec.get("proxy_groups", {})
        if group_spec:
            for rel in [provider_rel, expanded_rel]:
                if not rel:
                    continue
                path = safe_path(root, rel)
                if path.is_file():
                    lines = read_lines(path)
                    if transform_proxy_groups(lines, group_spec) != lines:
                        issues.append(f"configured proxy-group policy is not applied: {rel}")
    fallback_rule = config.get("rule_precedence", {}).get("fallback_rule")
    if fallback_rule:
        expected = "- " + fallback_rule
        for rel in [config.get("rule_precedence", {}).get("profile"), config.get("rule_precedence", {}).get("expanded_profile")]:
            if not rel:
                continue
            path = safe_path(root, rel)
            if not path.is_file():
                continue
            top_level_rules = [line.strip() for line in read_lines(path) if line.startswith("- ")]
            if top_level_rules.count(expected) != 1:
                issues.append(f"configured MATCH fallback must appear exactly once in {rel}: {fallback_rule}")
            elif not top_level_rules or top_level_rules[-1] != expected:
                issues.append(f"configured MATCH fallback must be last in {rel}: {fallback_rule}")
    shadowrocket_spec = config.get("shadowrocket_export", {})
    if shadowrocket_spec.get("enabled", False):
        output_rel = shadowrocket_spec.get("output_path")
        report_rel = shadowrocket_spec.get("report_path")
        output_path = safe_path(root, output_rel) if output_rel else None
        report_path = safe_path(root, report_rel) if report_rel else None
        if not output_path or not output_path.is_file():
            issues.append(f"Shadowrocket output missing: {output_rel}")
        else:
            lines = read_lines(output_path)
            for section in shadowrocket_spec.get("required_sections", []):
                if lines.count(section) != 1:
                    issues.append(f"Shadowrocket output must contain exactly one {section} section: {output_rel}")
            section_header = shadowrocket_spec.get("section_header", "[Rule]")
            if lines.count(section_header) != 1:
                issues.append(f"Shadowrocket output must contain exactly one {section_header} section: {output_rel}")
            rule_start = lines.index(section_header) if section_header in lines else -1
            rule_end = next((index for index in range(rule_start + 1, len(lines))
                             if lines[index].startswith("[") and lines[index].endswith("]")), len(lines)) if rule_start >= 0 else -1
            rule_lines = lines[rule_start + 1:rule_end] if rule_start >= 0 else []
            rendered_rules = [line.strip() for line in rule_lines if line.strip() and not line.lstrip().startswith("#")]
            fallback_rule_type = shadowrocket_spec.get("fallback_rule_type", "FINAL")
            source_fallback = shadowrocket_spec.get("fallback_source_rule", "")
            source_parts = [part.strip() for part in source_fallback.split(",")]
            fallback_policy = shadowrocket_spec.get("policy_map", {}).get(source_parts[-1]) if source_parts else None
            expected_fallback = f"{fallback_rule_type},{fallback_policy}" if fallback_policy else None
            if not expected_fallback or rendered_rules.count(expected_fallback) != 1 or rendered_rules[-1:] != [expected_fallback]:
                issues.append(f"Shadowrocket fallback must be last and unique: {output_rel}")
            supported = set(shadowrocket_spec.get("supported_rule_types", [])) | {fallback_rule_type}
            builtin_policies = set(shadowrocket_spec.get("builtin_policies", ["DIRECT", "PROXY", "REJECT"]))
            group_header = shadowrocket_spec.get("proxy_group_header", "[Proxy Group]")
            group_start = lines.index(group_header) if group_header in lines else -1
            group_end = next((index for index in range(group_start + 1, len(lines))
                              if lines[index].startswith("[") and lines[index].endswith("]")), len(lines)) if group_start >= 0 else -1
            group_names = {line.split("=", 1)[0].strip() for line in lines[group_start + 1:group_end]
                           if "=" in line and not line.lstrip().startswith("#")} if group_start >= 0 else set()
            for rule in rendered_rules:
                parts = [part.strip() for part in rule.split(",")]
                kind = parts[0]
                if kind not in supported:
                    issues.append(f"Unsupported rule type in Shadowrocket output: {kind}")
                    break
                policy = parts[1] if kind == fallback_rule_type and len(parts) == 2 else (parts[2] if len(parts) >= 3 else None)
                if policy and policy not in builtin_policies and policy not in group_names:
                    issues.append(f"Shadowrocket policy has no proxy group: {policy}")
                    break
            if report_path and not report_path.is_file():
                issues.append(f"Shadowrocket export report missing: {report_rel}")
            elif report_path and output_path.is_file():
                try:
                    metadata = json.loads(report_path.read_text(encoding="utf-8"))
                    if metadata.get("rules_written") != len(rendered_rules):
                        issues.append(f"Shadowrocket export rule count does not match its report: {report_rel}")
                    if metadata.get("proxy_groups_written") != len(group_names):
                        issues.append(f"Shadowrocket policy group count does not match its report: {report_rel}")
                except (OSError, json.JSONDecodeError):
                    issues.append(f"Invalid Shadowrocket export report: {report_rel}")
    precedence = validate_precedence(root, config)
    if precedence["status"] != "pass":
        issues.append("AI profile precedence checks failed")
    unresolved = [item for item in config.get("unresolved_items", []) if item.get("status") == "blocking"]
    issues.extend(f"unresolved blocker {item['id']}: {item['item']}" for item in unresolved)
    return not issues, issues


def parser() -> argparse.ArgumentParser:
    argp = argparse.ArgumentParser(description=__doc__)
    argp.add_argument("command", choices=["audit", "analyze", "plan", "apply", "verify", "rollback", "export-shadowrocket"])
    argp.add_argument("--root", type=Path, default=Path.cwd())
    argp.add_argument("--config", type=Path, default=None)
    argp.add_argument("--backup-dir", type=Path, default=None)
    argp.add_argument("--report-dir", type=Path, default=None)
    argp.add_argument("--restore", type=Path, default=None, help="backup directory for rollback")
    argp.add_argument("--apply", action="store_true", help="perform configured destructive writes/deletes")
    argp.add_argument("--dry-run", action="store_true", help="force report-only mode")
    argp.add_argument("--verbose", action="store_true")
    return argp


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    root = args.root.resolve()
    config_path = args.config or (Path(__file__).resolve().parent / "config.json")
    config = load_config(config_path.resolve())
    backup_base = args.backup_dir.resolve() if args.backup_dir else root / config.get("backup", {}).get("path", ".ruleset-backup")
    report_dir = args.report_dir.resolve() if args.report_dir else root / config.get("reports", {}).get("path", "reports")

    if args.command == "rollback":
        if not args.restore:
            raise RulesetError("rollback requires --restore BACKUP_DIR")
        restore_backup(root, args.restore.resolve())
        print(f"Restored backup: {args.restore.resolve()}")
        return 0
    if args.command == "export-shadowrocket":
        generator = root / "tools/profilegen/build_shadowrocket.py"
        if not generator.is_file():
            raise RulesetError(f"Shadowrocket generator not found: {generator}")
        subprocess.run([sys.executable, str(generator), "--root", str(root)], check=True)
        return 0
    if args.command == "verify":
        ok, issues = verify(root, config)
        warnings = [item for item in config.get("unresolved_items", [])
                    if item.get("status") in {"warning", "pending", "resolved-to-review"}]
        out = {"status": "pass" if ok else "fail", "issues": issues, "warnings": warnings,
               "checked_utc": datetime.now(timezone.utc).isoformat()}
        report_dir.mkdir(parents=True, exist_ok=True)
        (report_dir / "verification.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        report_lines = ["# Verification Report", "", "Status: **" + out["status"].upper() + (f" (WITH {len(warnings)} WARNINGS)" if warnings and ok else "") + "**", ""]
        report_lines.extend([f"- FAIL: {x}" for x in issues] if issues else ["All configured checks passed."])
        if warnings:
            report_lines += ["", "## Unresolved warnings", ""]
            report_lines.extend(f"- **{item.get('id', 'warning')}** — {item.get('item', '')} {item.get('required_action', '')}" for item in warnings)
        (report_dir / "verification.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
        print(out["status"].upper() + (f" (WITH {len(warnings)} WARNINGS)" if warnings and ok else ""))
        for issue in issues:
            print(f"- {issue}")
        return 0 if ok else 2

    if args.command in {"audit", "analyze"}:
        result = build_analysis(root, config, report_dir)
        print(json.dumps(result["audit"]["summary"], ensure_ascii=False, indent=2))
        print(f"Wrote analysis under {root / 'analysis'}")
        return 0

    if args.command == "apply" and not args.apply and not args.dry_run:
        raise RulesetError("apply requires the explicit --apply flag; otherwise use plan")

    changes, ops = build_changes(root, config)
    plan = render_plan(root, config, changes, ops)
    if args.command == "plan" or args.dry_run:
        write_run_outputs(root, report_dir, plan, None)
        print(f"DRY-RUN: {len(plan['changes'])} file changes; report: {report_dir / 'latest-change-report.md'}")
        return 0
    if args.command != "apply" and args.apply is False:
        write_run_outputs(root, report_dir, plan, None)
        print(f"DRY-RUN: {len(plan['changes'])} file changes; report: {report_dir / 'latest-change-report.md'}")
        return 0
    plan["mode"] = "APPLY"
    backup = backup_and_apply(root, backup_base, changes) if changes else None
    write_run_outputs(root, report_dir, plan, str(backup) if backup else None)
    print(f"APPLIED: {len(plan['changes'])} file changes; backup: {backup or 'none'}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RulesetError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
