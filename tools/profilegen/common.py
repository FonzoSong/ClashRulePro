"""Shared configuration model loading and profile generation helpers."""

from __future__ import annotations

import argparse
import csv
import ipaddress
import json
import os
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = Path("config/routing.json")
GROUP_TYPES = {"select", "url-test", "fallback", "load-balance", "random"}
BUILTIN_POLICIES = {"DIRECT", "PROXY", "REJECT", "REJECT-DROP", "REJECT-IMG"}


class ProfileError(RuntimeError):
    """Raised when the shared routing model is invalid or cannot be generated."""


def load_model(root: Path) -> dict[str, Any]:
    path = root / MODEL_PATH
    try:
        model = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProfileError(f"Cannot load routing model {path}: {exc}") from exc
    validate_model(root, model)
    return model


def validate_model(root: Path, model: dict[str, Any]) -> None:
    groups = model.get("proxy_groups")
    sets = model.get("rule_sets")
    routes = model.get("routes")
    if not isinstance(groups, list) or not isinstance(sets, list) or not isinstance(routes, list):
        raise ProfileError("routing.json must define proxy_groups, rule_sets, and routes lists")

    group_names = [item.get("name") for item in groups]
    if not all(isinstance(name, str) and name for name in group_names) or len(set(group_names)) != len(group_names):
        raise ProfileError("Proxy group names must be non-empty and unique")
    group_names_set = set(group_names)
    set_ids = [item.get("id") for item in sets]
    if not all(isinstance(value, str) and value for value in set_ids) or len(set(set_ids)) != len(set_ids):
        raise ProfileError("Rule set IDs must be non-empty and unique")
    set_index = {item["id"]: item for item in sets}

    for group in groups:
        group_type = group.get("type")
        if group_type not in GROUP_TYPES:
            raise ProfileError(f"Unsupported proxy group type {group_type!r} in {group.get('name')}")
        if group.get("strategy") and group_type != "load-balance":
            raise ProfileError(f"Clash balancing strategy requires a load-balance group: {group.get('name')}")
        for policy in group.get("proxies", []):
            if policy not in group_names_set and policy not in BUILTIN_POLICIES:
                raise ProfileError(f"Proxy group {group['name']} references unknown policy {policy!r}")
        options = group.get("proxies", [])
        default = group.get("default-selected")
        if default is not None and options and default not in options:
            raise ProfileError(f"Default policy {default!r} is not an option in group {group['name']}")
        if group.get("include-all") and not (group.get("filter") or group.get("exclude-filter")):
            raise ProfileError(f"Dynamic group {group['name']} needs a node filter")
        if group.get("proxies") and (group.get("filter") or group.get("exclude-filter")):
            raise ProfileError(f"Group {group['name']} cannot mix explicit policies and node filters")
        for filter_value in (group.get("filter"), group.get("exclude-filter")):
            if filter_value and "," in filter_value:
                raise ProfileError(f"Shadowrocket policy-regex-filter cannot safely encode commas in {group['name']}")

    for rule_set in sets:
        url = rule_source_url(model, rule_set)
        sr_url = rule_source_url(model, rule_set, shadowrocket=True)
        for label, value in (("url", url), ("Shadowrocket URL", sr_url)):
            if not isinstance(value, str) or not value.startswith("https://"):
                raise ProfileError(f"Rule set {rule_set.get('id')} has invalid {label}: {value!r}")
        if rule_set.get("behavior") not in {"domain", "classical", "ipcidr"}:
            raise ProfileError(f"Rule set {rule_set.get('id')} has unsupported Clash behavior")
        if rule_set.get("source_path"):
            source_path = root / rule_set["source_path"]
            if not source_path.is_file():
                raise ProfileError(f"Maintained rule source is missing: {source_path}")

    for route in routes:
        target = route.get("target")
        if target not in group_names_set and target not in BUILTIN_POLICIES:
            raise ProfileError(f"Route references unknown policy {target!r}")
        if route.get("kind") == "rule-set" and route.get("set") not in set_index:
            raise ProfileError(f"Route references unknown rule set {route.get('set')!r}")
        if route.get("kind") not in {"rule-set", "match"}:
            raise ProfileError(f"Unsupported route kind: {route.get('kind')!r}")
    if not routes or routes[-1].get("kind") != "match":
        raise ProfileError("The final route must be a MATCH fallback")


def route_rules(model: dict[str, Any]) -> list[str]:
    output = []
    for route in model["routes"]:
        if route["kind"] == "rule-set":
            output.append(f"RULE-SET,{route['set']},{route['target']}")
        else:
            output.append(f"MATCH,{route['target']}")
    return output


def rule_source_url(model: dict[str, Any], rule_set: dict[str, Any], shadowrocket: bool = False) -> str:
    """Resolve a source path against the configured host; external sources use a named base."""
    sr = rule_set.get("sr", {})
    raw_base = model["metadata"]["raw_base_url"].rstrip("/")
    if shadowrocket and sr.get("asset_path"):
        return raw_base + "/" + sr["asset_path"].lstrip("/")
    if shadowrocket and sr.get("url"):
        return sr["url"]
    external = rule_set.get("external_source")
    if external:
        bases = model["metadata"].get("external_rule_sources", {})
        base = bases.get(external.get("base"))
        if not base or not external.get("path"):
            raise ProfileError(f"Rule set {rule_set.get('id')} has an invalid external source definition")
        return base.rstrip("/") + "/" + urllib.parse.quote(external["path"].lstrip("/"), safe="/")
    if rule_set.get("url"):
        return rule_set["url"]
    if rule_set.get("source_path"):
        return raw_base + "/" + urllib.parse.quote(rule_set["source_path"].lstrip("/"), safe="/")
    raise ProfileError(f"Rule set {rule_set.get('id')} has no URL or source path")


def clash_providers(model: dict[str, Any]) -> dict[str, dict[str, Any]]:
    providers = {}
    for item in model["rule_sets"]:
        providers[item["id"]] = {
            "type": "http",
            "behavior": item["behavior"],
            "format": item.get("format", "text"),
            "url": rule_source_url(model, item),
            "path": item.get("cache_path", f"./rule-providers/{item['id']}.yaml"),
            "interval": int(item.get("interval", model["defaults"]["rule_provider_interval"])),
        }
    return providers


def render_clash(model: dict[str, Any], embedded_rules: bool) -> bytes:
    document = {
        "rule-providers": clash_providers(model),
        "proxy-groups": model["proxy_groups"],
        "rules" if embedded_rules else "prepend-rules": route_rules(model),
    }
    header = "# Generated by tools/profilegen/build_clashrule.py; edit config/routing.json.\n" if embedded_rules else "# Generated by tools/profilegen/build_clash.py; edit config/routing.json.\n"
    body = yaml.safe_dump(document, allow_unicode=True, sort_keys=False, width=120)
    return (header + body).encode("utf-8")


def _source_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ProfileError(f"Cannot read rule source {path}: {exc}") from exc


def _parse_direct_for_shadowrocket(root: Path, source_rel: str) -> tuple[list[str], int]:
    supported = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6"}
    output: list[str] = []
    omitted = 0
    for line_number, raw in enumerate(_source_lines(root / source_rel), start=1):
        value = raw.strip()
        if not value or value.startswith("#"):
            continue
        fields = next(csv.reader([value]))
        kind = fields[0].strip().upper()
        if kind == "PROCESS-NAME":
            omitted += 1
            continue
        if kind not in supported or len(fields) < 2:
            raise ProfileError(f"Unsupported direct rule at {source_rel}:{line_number}: {value}")
        argument = fields[1].strip()
        if kind in {"IP-CIDR", "IP-CIDR6"}:
            try:
                network = ipaddress.ip_network(argument, strict=False)
            except ValueError as exc:
                raise ProfileError(f"Invalid CIDR at {source_rel}:{line_number}: {argument}") from exc
            expected_version = 4 if kind == "IP-CIDR" else 6
            if network.version != expected_version:
                raise ProfileError(f"CIDR family mismatch at {source_rel}:{line_number}: {argument}")
            argument = str(network)
        output.append(f"{kind},{argument}")
    return output, omitted


def _parse_ipcidr_source(root: Path, source_rel: str) -> list[str]:
    output = []
    seen = set()
    for line_number, raw in enumerate(_source_lines(root / source_rel), start=1):
        value = raw.strip()
        if not value or value.startswith("#"):
            continue
        fields = next(csv.reader([value]))
        candidate = fields[-1].strip() if fields[0].upper() in {"IP-CIDR", "IP-CIDR6"} else value
        try:
            network = ipaddress.ip_network(candidate, strict=False)
        except ValueError as exc:
            raise ProfileError(f"Expected a CIDR at {source_rel}:{line_number}: {value}") from exc
        kind = "IP-CIDR" if network.version == 4 else "IP-CIDR6"
        rendered = f"{kind},{network},no-resolve"
        if rendered not in seen:
            output.append(rendered)
            seen.add(rendered)
    return output


def materialized_assets(root: Path, model: dict[str, Any]) -> tuple[dict[str, bytes], dict[str, int]]:
    artifacts: dict[str, bytes] = {}
    statistics = {"shadowrocket_dropped_process_name": 0}
    for item in model["rule_sets"]:
        sr = item.get("sr", {})
        if not sr.get("asset_path"):
            continue
        if sr.get("format") == "generated-classical":
            lines, omitted = _parse_direct_for_shadowrocket(root, sr["source_file"])
            statistics["shadowrocket_dropped_process_name"] += omitted
        elif sr.get("format") == "generated-ipcidr":
            lines = _parse_ipcidr_source(root, sr["source_file"])
        else:
            raise ProfileError(f"Unknown Shadowrocket conversion for {item['id']}: {sr.get('format')}")
        artifacts[sr["asset_path"]] = ("\n".join(lines) + "\n").encode("utf-8")
    return artifacts, statistics


def _filter_regex(group: dict[str, Any]) -> str | None:
    positive = group.get("filter")
    negative = group.get("exclude-filter")
    if not positive and not negative:
        return None
    expressions = [str(item) for item in (positive, negative) if item]
    flags = "(?i)" if any(item.startswith("(?i)") for item in expressions) else ""
    positive = positive.removeprefix("(?i)") if positive else None
    negative = negative.removeprefix("(?i)") if negative else None
    tests = []
    if positive:
        tests.append(f"(?=.*(?:{positive}))")
    if negative:
        tests.append(f"(?!.*(?:{negative}))")
    return flags + "^" + "".join(tests) + ".*$"


def render_shadowrocket_group(group: dict[str, Any], default_timeout_ms: int) -> str:
    name = group["name"]
    group_type = group["type"]
    items = [name, group_type]
    pattern = _filter_regex(group)
    policies = group.get("proxies", [])
    if pattern:
        items.append(f"policy-regex-filter={pattern}")
    else:
        items.extend(policies)

    if group_type in {"url-test", "fallback", "load-balance"}:
        test_url = group.get("url")
        if test_url:
            items.append(f"url={test_url}")
        if group.get("interval") is not None:
            items.append(f"interval={int(group['interval'])}")
        timeout = group.get("timeout", default_timeout_ms)
        items.append(f"timeout={int(timeout)}")
        if group.get("tolerance") is not None:
            items.append(f"tolerance={int(group['tolerance'])}")
    if group_type == "select":
        default = group.get("default-selected")
        try:
            selected_index = policies.index(default) if default is not None else 0
        except ValueError as exc:
            raise ProfileError(f"Default policy {default!r} is not selectable in group {name}") from exc
        items.append(f"select={selected_index}")

    unknown = set(group) - {"name", "type", "proxies", "default-selected", "filter", "exclude-filter", "include-all", "url", "interval", "timeout", "tolerance", "lazy", "strategy"}
    if unknown:
        raise ProfileError(f"Shadowrocket conversion does not support {sorted(unknown)} in group {name}")
    return f"{name}=" + ",".join(items[1:])


def render_shadowrocket(model: dict[str, Any]) -> bytes:
    settings = model["shadowrocket"]["general"]
    lines = [
        "# Generated by tools/profilegen/build_shadowrocket.py; edit config/routing.json.",
        "# Rule sources and routing targets are URL-backed; proxy nodes come from your Shadowrocket subscriptions.",
        "",
        "[General]",
    ]
    lines.extend(f"{key} = {value}" for key, value in settings.items())
    lines += ["", "[Proxy]", f"# {model['shadowrocket']['proxy_nodes_comment']}", "", "[Proxy Group]"]
    timeout = int(model["shadowrocket"].get("default_timeout_ms", 5000))
    for group in model["proxy_groups"]:
        if group.get("strategy"):
            lines.append(f"# Clash strategy={group['strategy']} is not selectable in SR; the native load-balance mode is used for {group['name']}.")
        if group.get("lazy") is not None:
            lines.append(f"# Clash lazy={str(group['lazy']).lower()} is not expressed in SR; SR manages tests for {group['name']} natively.")
        lines.append(render_shadowrocket_group(group, timeout))
    lines += ["", "[Rule]"]
    by_id = {item["id"]: item for item in model["rule_sets"]}
    for route in model["routes"]:
        if route["kind"] == "match":
            lines.append(f"FINAL,{route['target']}")
            continue
        rule_set = by_id[route["set"]]
        sr = rule_set["sr"]
        syntax = "DOMAIN-SET" if sr["format"] == "domain-set" else "RULE-SET"
        lines.append(f"{syntax},{rule_source_url(model, rule_set, shadowrocket=True)},{route['target']}")
    return ("\n".join(lines) + "\n").encode("utf-8")


def expected_outputs(root: Path, model: dict[str, Any], target: str) -> dict[str, bytes]:
    assets, _ = materialized_assets(root, model)
    if target == "shadowrocket":
        output = render_shadowrocket(model)
        output_path = "profiles/ProRules-shadowrocket.conf"
    elif target == "clash":
        output = render_clash(model, embedded_rules=False)
        output_path = "profiles/ProRules.yaml"
    elif target == "clashrule":
        output = render_clash(model, embedded_rules=True)
        output_path = "profiles/ProRules-rules.yaml"
    else:
        raise ProfileError(f"Unknown generator target {target}")
    expected = {**assets, output_path: output}
    validate_generated_output(model, target, expected)
    return expected


def validate_generated_output(model: dict[str, Any], target: str, files: dict[str, bytes]) -> None:
    """Parse each generated profile and check its rule/group references before writing."""
    yaml_path = next((path for path in files if path.endswith(".yaml")), None)
    if yaml_path:
        document = yaml.safe_load(files[yaml_path].decode("utf-8"))
        if not isinstance(document, dict):
            raise ProfileError(f"Generated Clash profile is not a YAML mapping: {yaml_path}")
        route_key = "rules" if target == "clashrule" else "prepend-rules"
        expected_routes = route_rules(model)
        if document.get(route_key) != expected_routes:
            raise ProfileError(f"Generated Clash route references are invalid: {yaml_path}")
        if document.get("proxy-groups") != model["proxy_groups"]:
            raise ProfileError(f"Generated Clash proxy groups diverge from the shared model: {yaml_path}")
        providers = document.get("rule-providers", {})
        if set(providers) != {item["id"] for item in model["rule_sets"]}:
            raise ProfileError(f"Generated Clash provider IDs do not match the shared model: {yaml_path}")
        for item in model["rule_sets"]:
            if providers[item["id"]].get("url") != rule_source_url(model, item):
                raise ProfileError(f"Generated provider URL does not match {item['id']}: {yaml_path}")

    if target == "shadowrocket":
        conf = files["profiles/ProRules-shadowrocket.conf"].decode("utf-8")
        sections: dict[str, list[str]] = {}
        current = None
        for line in conf.splitlines():
            if line.startswith("[") and line.endswith("]"):
                current = line[1:-1]
                if current in sections:
                    raise ProfileError(f"Duplicate Shadowrocket section [{current}]")
                sections[current] = []
            elif current:
                sections[current].append(line)
        required = {"General", "Proxy", "Proxy Group", "Rule"}
        if not required.issubset(sections):
            raise ProfileError(f"Shadowrocket profile is missing sections: {sorted(required-set(sections))}")
        groups = [line for line in sections["Proxy Group"] if line.strip() and not line.lstrip().startswith("#")]
        expected_names = [item["name"] for item in model["proxy_groups"]]
        if [line.split("=", 1)[0] for line in groups] != expected_names:
            raise ProfileError("Shadowrocket group names do not match the shared model")
        if [line.split("=", 1)[1].split(",", 1)[0] for line in groups] != [item["type"] for item in model["proxy_groups"]]:
            raise ProfileError("Shadowrocket group types do not match the shared model")
        route_lines = [line for line in sections["Rule"] if line.strip() and not line.lstrip().startswith("#")]
        expected_lines = []
        by_id = {item["id"]: item for item in model["rule_sets"]}
        for route in model["routes"]:
            if route["kind"] == "match":
                expected_lines.append(f"FINAL,{route['target']}")
            else:
                rule_set = by_id[route["set"]]
                syntax = "DOMAIN-SET" if rule_set["sr"]["format"] == "domain-set" else "RULE-SET"
                expected_lines.append(f"{syntax},{rule_source_url(model, rule_set, shadowrocket=True)},{route['target']}")
        if route_lines != expected_lines:
            raise ProfileError("Shadowrocket rule lines or policy mappings do not match the shared model")


def check_remote_urls(model: dict[str, Any], repository_urls: bool = False,
                      timeout: float = 15.0) -> tuple[list[str], list[str]]:
    """Check either external URLs or this repository's raw URLs."""
    sources: dict[str, bool] = {}
    own_base = model["metadata"]["raw_base_url"].rstrip("/") + "/"
    for item in model["rule_sets"]:
        source_url = rule_source_url(model, item)
        sources[source_url] = source_url.startswith(own_base)
        sr_url = rule_source_url(model, item, shadowrocket=True)
        sources[sr_url] = sr_url.startswith(own_base)
    checked, errors = [], []
    for url, self_hosted in sources.items():
        if self_hosted != repository_urls:
            continue
        request = urllib.request.Request(url, headers={"Range": "bytes=0-0", "User-Agent": "ClashRulePro-profile-validator"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                response.read(1)
                if response.status >= 400:
                    errors.append(f"HTTP {response.status}: {url}")
                else:
                    checked.append(url)
        except (OSError, urllib.error.URLError, TimeoutError) as exc:
            errors.append(f"{url}: {exc}")
    return checked, errors


def add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="repository root (defaults to this checkout)")
    parser.add_argument("--check", action="store_true", help="validate generated files without changing them")
    parser.add_argument("--check-urls", action="store_true", help="check external upstream rule URLs over HTTPS")
    parser.add_argument("--check-repository-urls", action="store_true", help="check this repository's raw URLs over HTTPS; run after publishing changes")


def run_generator(target: str, args: argparse.Namespace) -> int:
    root = args.root.resolve()
    try:
        model = load_model(root)
        expected = expected_outputs(root, model, target)
        differences = []
        for relative_path, data in expected.items():
            path = root / relative_path
            current = path.read_bytes() if path.is_file() else None
            if current != data:
                differences.append(relative_path)
                if not args.check:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    temporary_name = None
                    try:
                        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent,
                                                         prefix=f".{path.name}.", suffix=".tmp",
                                                         delete=False) as handle:
                            temporary_name = handle.name
                            handle.write(data)
                            handle.flush()
                            os.fsync(handle.fileno())
                        os.replace(temporary_name, path)
                    finally:
                        if temporary_name and os.path.exists(temporary_name):
                            os.unlink(temporary_name)
        if args.check and differences:
            print("Out of date: " + ", ".join(differences), file=sys.stderr)
            return 1
        if args.check:
            print(f"{target}: generated files are current ({len(expected)} files checked)")
        elif differences:
            print(f"{target}: updated {', '.join(differences)}")
        else:
            print(f"{target}: outputs are current; no changes needed")

        if args.check_urls:
            checked, errors = check_remote_urls(model)
            for error in errors:
                print(f"URL check failed: {error}", file=sys.stderr)
            if errors:
                return 1
            print(f"External upstream rule URLs reachable: {len(checked)}")
        if args.check_repository_urls:
            checked, errors = check_remote_urls(model, repository_urls=True)
            for error in errors:
                print(f"Repository URL check failed: {error}", file=sys.stderr)
            if errors:
                return 1
            print(f"Repository-hosted raw rule URLs reachable: {len(checked)}")
        return 0
    except (ProfileError, yaml.YAMLError) as exc:
        print(f"{target}: {exc}", file=sys.stderr)
        return 2


def common_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    add_common_args(parser)
    return parser
