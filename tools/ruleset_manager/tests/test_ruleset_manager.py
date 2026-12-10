import json
import re
import tempfile
import unittest
from pathlib import Path

from tools.ruleset_manager.ruleset_manager import (
    RulesetError,
    backup_and_apply,
    build_changes,
    classify_line,
    compact_ordered_rule_lines,
    compact_rule_lines,
    edit_profile_text,
    generated_rules,
    main,
    restore_backup,
    render_shadowrocket_rules,
    transform_proxy_groups,
    validate_precedence,
    verify,
)

REGION_NODE_EXCLUSION = (
    r"((1\.[0-9]*[1-9]|[2-9](\.[0-9]+)?|[1-9][0-9]+(\.[0-9]+)?)\s*[xX×倍]|"
    r"[xX×]\s*(1\.[0-9]*[1-9]|[2-9](\.[0-9]+)?|[1-9][0-9]+(\.[0-9]+)?)|"
    r"[二两三四五六七八九十百]+倍|双倍)"
)


class RulesetManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def config(self):
        return {
            "schema_version": 1,
            "dry_run": True,
            "scope": {
                "whitelist_dirs": ["AI", "Apple", "review"],
                "exclusive_categories": ["AI", "Apple"],
                "data_files": ["direct", "reject", "gfw"],
            },
            "cleanup": {
                "empty_file_cleanup": {"enabled": True, "directories": ["AI", "Apple", "review"], "preserve_paths": []},
                "whitelist_cleanup": {"enabled": True, "whitelist_dirs": ["AI", "Apple", "review"], "protected_top_level": ["README.md", "build", "reports", "analysis", "tools", "profiles", "docs", "direct", "reject", "gfw", ".gitignore"]},
            },
            "domain_ownership": [],
            "review": {"directory": "review"},
            "review_merge_map": [],
            "integrations": [],
            "keyword_rules": [], "suffix_rules": [], "cidr_rules": [],
            "generated_rules": {"path": None},
            "rule_precedence": {"profile": "profiles/ProRules.yaml", "expanded_profile": "profiles/ProRules-rules.yaml", "ai_provider_names": ["ai_openai"], "ordinary_provider_names": ["apple_apple"], "ai_targets": ["OpenAI"], "ordered_blocks": []},
            "parent_child_conflicts": [],
            "unresolved_items": [],
            "file_ownership": {},
            "verification": {"required_files": []},
        }

    def test_cidr_is_never_classified_as_domain(self):
        self.assertEqual(classify_line("IP-CIDR,192.0.2.0/24,no-resolve"), ("IP-CIDR", "192.0.2.0/24"))
        self.assertEqual(classify_line("2001:db8::/32"), ("IP-CIDR6", "2001:db8::/32"))
        self.assertEqual(classify_line("DOMAIN-SUFFIX,example.com"), ("DOMAIN-SUFFIX", "example.com"))

    def test_keywords_and_suffixes_sort_by_configured_priority(self):
        cfg = self.config()
        cfg["keyword_rules"] = [{"type": "DOMAIN-KEYWORD", "value": "example", "target": "AI", "priority": 10, "order": 0}]
        cfg["suffix_rules"] = [{"type": "DOMAIN-SUFFIX", "value": "example.com", "target": "AI", "priority": 20, "order": 0}]
        cfg["cidr_rules"] = [{"type": "IP-CIDR", "value": "192.0.2.0/24", "target": "DIRECT", "priority": 30, "order": 0, "no_resolve": True}]
        self.assertEqual(generated_rules(cfg), ["DOMAIN-KEYWORD,example,AI", "DOMAIN-SUFFIX,example.com,AI", "IP-CIDR,192.0.2.0/24,DIRECT,no-resolve"])

    def test_cidr_family_mismatch_is_rejected(self):
        cfg = self.config()
        cfg["cidr_rules"] = [{"type": "IP-CIDR", "value": "2001:db8::/32", "target": "DIRECT", "priority": 1}]
        with self.assertRaises(RulesetError):
            generated_rules(cfg)

    def test_explicit_domain_ownership_removes_duplicate_only_from_configured_source(self):
        (self.root / "AI").mkdir()
        (self.root / "Apple").mkdir()
        (self.root / "AI" / "openai").write_text("example.ai\n", encoding="utf-8")
        (self.root / "Apple" / "apple").write_text("example.ai\nkeep.apple\n", encoding="utf-8")
        cfg = self.config()
        cfg["domain_ownership"] = [{"domain": "example.ai", "remove_from": ["Apple/apple"], "decision": "retain", "reason": "explicit fixture decision"}]
        changes, ops = build_changes(self.root, cfg)
        self.assertEqual(changes["Apple/apple"], b"keep.apple\n")
        self.assertEqual(ops[0]["action"], "remove-duplicate")

    def test_review_merges_only_explicit_lines_and_keeps_unmapped(self):
        (self.root / "review").mkdir()
        (self.root / "review" / "inbox").write_text("example.com\nunknown.test\n", encoding="utf-8")
        cfg = self.config()
        cfg["review_merge_map"] = [{"source": "review/inbox", "line": 1, "target": "Apple/apple", "decision": "merge", "reason": "fixture", "consume_source": True}]
        changes, ops = build_changes(self.root, cfg)
        self.assertEqual(changes["Apple/apple"], b"example.com\n")
        self.assertEqual(changes["review/inbox"], b"unknown.test\n")
        self.assertEqual([x["action"] for x in ops if x["action"].startswith("review-")], ["review-merge"])

    def test_direct_and_telegram_integrations_preserve_network_types(self):
        (self.root / "direct").write_text("DOMAIN-SUFFIX,old.example\n", encoding="utf-8")
        (self.root / "applications").write_text("Example.exe\n", encoding="utf-8")
        (self.root / "cncidr").write_text("192.0.2.0/24\n", encoding="utf-8")
        (self.root / "telegramcidr").write_text("2001:db8::/32\n", encoding="utf-8")
        (self.root / "Media").mkdir()
        cfg = self.config()
        cfg["integrations"] = [
            {"name": "direct", "sources": ["applications", "cncidr"], "target": "direct", "required_type": ["PROCESS-NAME", "IP-CIDR", "IP-CIDR6"], "converters_by_source": {"applications": {"plain": "PROCESS-NAME,{value}"}, "cncidr": {"IP-CIDR": "IP-CIDR,{value}", "IP-CIDR6": "IP-CIDR6,{value}"}}},
            {"name": "telegram", "sources": ["telegramcidr"], "target": "Media/telegram", "required_type": ["IP-CIDR", "IP-CIDR6"]},
        ]
        changes, _ = build_changes(self.root, cfg)
        self.assertIn(b"PROCESS-NAME,Example.exe", changes["direct"])
        self.assertIn(b"IP-CIDR,192.0.2.0/24", changes["direct"])
        self.assertEqual(changes["Media/telegram"], b"2001:db8::/32\n")

    def test_unexpected_domain_in_cidr_source_fails_closed(self):
        (self.root / "source").write_text("not-a-cidr.example\n", encoding="utf-8")
        cfg = self.config()
        cfg["integrations"] = [{"name": "telegram", "sources": ["source"], "target": "Media/telegram", "required_type": ["IP-CIDR", "IP-CIDR6"]}]
        with self.assertRaises(RulesetError):
            build_changes(self.root, cfg)

    def test_empty_cleanup_and_whitelist_cleanup_are_planned(self):
        (self.root / "AI").mkdir()
        (self.root / "Apple").mkdir()
        (self.root / "AI" / "empty").write_bytes(b"")
        (self.root / "Apple" / "rule").write_text("example.com\n", encoding="utf-8")
        (self.root / "stray").mkdir()
        (self.root / "stray" / "rule").write_text("x.example\n", encoding="utf-8")
        cfg = self.config()
        changes, ops = build_changes(self.root, cfg)
        self.assertIsNone(changes["AI/empty"])
        self.assertIsNone(changes["stray"])
        self.assertEqual({x["action"] for x in ops}, {"delete-empty", "delete-outside-whitelist"})

    def test_apply_backup_and_rollback_restore_files_and_remove_created_files(self):
        (self.root / "old").write_text("before\n", encoding="utf-8")
        changes = {"old": b"after\n", "new": b"created\n"}
        backup = backup_and_apply(self.root, self.root / ".ruleset-backup", changes)
        self.assertEqual((self.root / "old").read_text(), "after\n")
        self.assertTrue((self.root / "new").exists())
        restore_backup(self.root, backup)
        self.assertEqual((self.root / "old").read_text(), "before\n")
        self.assertFalse((self.root / "new").exists())

    def test_symlink_target_is_refused(self):
        (self.root / "outside").write_text("safe\n", encoding="utf-8")
        try:
            (self.root / "alias").symlink_to(self.root / "outside")
        except OSError:
            self.skipTest("symlinks unavailable")
        with self.assertRaises(RulesetError):
            backup_and_apply(self.root, self.root / ".ruleset-backup", {"alias": b"unsafe\n"})

    def test_profile_edit_preserves_top_level_rule_list_and_replaces_keywords(self):
        (self.root / "profiles").mkdir()
        (self.root / "profiles" / "ProRules.yaml").write_text(
            "rule-providers:\n  ai_demo:\n    type: http\nproxy-groups:\n  - name: Test\n    type: select\n"
            "prepend-rules:\n- RULE-SET,reject,REJECT\n- DOMAIN-KEYWORD,old,AI\n"
            "- RULE-SET,ai_demo,AI\n- RULE-SET,apple_demo,Apple\n",
            encoding="utf-8",
        )
        (self.root / "profiles" / "ProRules-rules.yaml").write_text(
            "proxy-groups: []\nrules:\n- DOMAIN-KEYWORD,old,AI\n"
            "- DOMAIN-SUFFIX,ai.example,AI\n- DOMAIN-SUFFIX,old.example,Global\n"
            "- DOMAIN-SUFFIX,anchor.example,DIRECT\n- MATCH,Global\n",
            encoding="utf-8",
        )
        cfg = self.config()
        cfg["keyword_rules"] = [{"type": "DOMAIN-KEYWORD", "value": "new", "target": "AI", "priority": 10, "order": 0}]
        cfg["profile_updates"] = {
            "enabled": True,
            "provider_profile": "profiles/ProRules.yaml",
            "expanded_profile": "profiles/ProRules-rules.yaml",
            "remove_provider_keys": [],
            "file_targets": {},
            "add_providers": [],
            "add_prepend_rules": [],
            "remove_expanded_rules": [{"target": "Global", "types": ["DOMAIN-SUFFIX"]}],
            "expanded_ai_insert_before": "- DOMAIN-SUFFIX,anchor.example,DIRECT",
        }
        cfg["rule_precedence"]["ai_targets"] = ["AI"]
        result = edit_profile_text(self.root, cfg)
        main = result["profiles/ProRules.yaml"].decode("utf-8")
        expanded = result["profiles/ProRules-rules.yaml"].decode("utf-8")
        self.assertIn("- DOMAIN-KEYWORD,new,AI", main)
        self.assertNotIn("DOMAIN-KEYWORD,old,AI", main)
        self.assertIn("- RULE-SET,ai_demo,AI", main)
        self.assertNotIn("- DOMAIN-KEYWORD,old,AI", expanded)
        self.assertNotIn("DOMAIN-SUFFIX,old.example,Global", expanded)
        self.assertIn("- MATCH,Global", expanded)
        self.assertIn("- DOMAIN-KEYWORD,new,AI", expanded)
        cfg["rule_precedence"]["ai_provider_names"] = ["ai_demo"]
        cfg["rule_precedence"]["ordinary_provider_names"] = ["apple_demo"]
        cfg["rule_precedence"]["ai_targets"] = ["AI"]
        precedence = validate_precedence(self.root, cfg)
        self.assertEqual(precedence["status"], "pass")

    def test_profile_update_is_idempotent_after_configured_source_rows_are_removed(self):
        (self.root / "profiles").mkdir()
        (self.root / "Apple").mkdir()
        (self.root / "Apple" / "apple").write_text("keep.apple\n", encoding="utf-8")
        (self.root / "profiles" / "ProRules.yaml").write_text(
            "rule-providers:\n  ai_demo:\n    type: http\n  apple_demo:\n    type: http\n"
            "proxy-groups:\n  - name: Test\nprepend-rules:\n- RULE-SET,reject,REJECT\n"
            "- DOMAIN-KEYWORD,old,AI\n- RULE-SET,ai_demo,AI\n- RULE-SET,apple_demo,Apple\n",
            encoding="utf-8",
        )
        (self.root / "profiles" / "ProRules-rules.yaml").write_text(
            "rules:\n- DOMAIN-KEYWORD,old,AI\n- DOMAIN-SUFFIX,anchor.example,DIRECT\n",
            encoding="utf-8",
        )
        cfg = self.config()
        cfg["domain_ownership"] = [{"domain": "example.com", "remove_from": ["Apple/apple"], "decision": "retain"}]
        cfg["keyword_rules"] = [{"type": "DOMAIN-KEYWORD", "value": "new", "target": "AI", "priority": 10, "order": 0}]
        cfg["rule_precedence"]["ai_targets"] = ["AI"]
        cfg["profile_updates"] = {
            "enabled": True,
            "provider_profile": "profiles/ProRules.yaml",
            "expanded_profile": "profiles/ProRules-rules.yaml",
            "remove_provider_keys": [],
            "file_targets": {"Apple/apple": "Apple"},
            "add_providers": [{"key": "ai_extra", "source": "AI/extra", "url_template": "https://example.test/{source}", "local_path_template": "./providers/{key}.txt", "behavior": "classical", "insert_after": "ai_demo"}],
            "add_prepend_rules": [{"insert_after": "RULE-SET,ai_demo,AI", "rule": "RULE-SET,ai_extra,AI"}],
            "expanded_ai_insert_before": "- DOMAIN-SUFFIX,anchor.example,DIRECT",
        }
        first = edit_profile_text(self.root, cfg)
        (self.root / "profiles" / "ProRules.yaml").write_bytes(first["profiles/ProRules.yaml"])
        (self.root / "profiles" / "ProRules-rules.yaml").write_bytes(first["profiles/ProRules-rules.yaml"])
        second = edit_profile_text(self.root, cfg)
        self.assertEqual(first, second)
        self.assertEqual(first["profiles/ProRules.yaml"].decode().count("  ai_extra:"), 1)
        self.assertEqual(first["profiles/ProRules.yaml"].decode().count("RULE-SET,ai_extra,AI"), 1)

    def test_shadowrocket_export_maps_rules_skips_process_name_and_converts_match(self):
        source = (
            "proxy-groups:\n  - name: Test\nrules:\n"
            "- DOMAIN-KEYWORD,chatgpt,OpenAI\n"
            "- IP-CIDR6,2001:db8::/32,DIRECT,no-resolve\n"
            "- PROCESS-NAME,ExampleApp,DIRECT\n"
            "- MATCH,International\n"
        )
        spec = {
            "source_profile": "fixture.yaml",
            "section_header": "[Rule]",
            "source_section_marker": "rules:",
            "match_rule_type": "MATCH",
            "fallback_rule_type": "FINAL",
            "supported_rule_types": ["DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6"],
            "ignored_rule_types": {"PROCESS-NAME": "not expressible in this fixture"},
            "policy_map": {"OpenAI": "SR-AI", "DIRECT": "DIRECT", "International": "SR-Fallback"},
        }
        rendered, metadata = render_shadowrocket_rules(source, spec)
        text = rendered.decode("utf-8")
        self.assertIn("[Rule]\nDOMAIN-KEYWORD,chatgpt,SR-AI", text)
        self.assertIn("IP-CIDR6,2001:db8::/32,DIRECT,no-resolve", text)
        self.assertNotIn("PROCESS-NAME", text)
        self.assertTrue(text.endswith("FINAL,SR-Fallback\n"))
        self.assertEqual(metadata["rules_written"], 3)
        self.assertEqual(metadata["skipped_by_type"], {"PROCESS-NAME": 1})

    def test_apply_requires_flag_before_building_plan(self):
        config_path = self.root / "config.json"
        config_path.write_text(json.dumps(self.config()), encoding="utf-8")
        with self.assertRaisesRegex(RulesetError, "explicit --apply"):
            main(["apply", "--root", str(self.root), "--config", str(config_path)])
        self.assertFalse((self.root / "reports").exists())

    def test_existing_domain_rule_duplicates_are_reported_as_verification_failure(self):
        (self.root / "AI").mkdir()
        (self.root / "Apple").mkdir()
        (self.root / "AI" / "openai").write_text("example.com\n", encoding="utf-8")
        (self.root / "Apple" / "apple").write_text("example.com\n", encoding="utf-8")
        cfg = self.config()
        ok, issues = verify(self.root, cfg)
        self.assertFalse(ok)
        self.assertTrue(any("exclusive-category duplicate" in issue for issue in issues))

    def test_missing_review_target_inside_review_is_rejected(self):
        (self.root / "review").mkdir()
        (self.root / "review" / "inbox").write_text("example.com\n", encoding="utf-8")
        cfg = self.config()
        cfg["review_merge_map"] = [{"source": "review/inbox", "line": 1, "target": "review/out", "decision": "merge"}]
        with self.assertRaises(RulesetError):
            build_changes(self.root, cfg)

    def test_explicit_source_move_merges_records_and_removes_source(self):
        (self.root / "AI").mkdir()
        (self.root / "Repository").mkdir()
        (self.root / "AI" / "huggingface").write_text("hf.co\nhf.space\nhuggingface.co\n", encoding="utf-8")
        (self.root / "Repository" / "huggingface").write_text("huggingface.co\n", encoding="utf-8")
        cfg = self.config()
        cfg["scope"]["whitelist_dirs"] = ["AI", "Repository", "review"]
        cfg["scope"]["exclusive_categories"] = ["AI", "Repository"]
        cfg["cleanup"]["empty_file_cleanup"]["directories"] = ["AI", "Repository", "review"]
        cfg["source_moves"] = [{"source": "AI/huggingface", "target": "Repository/huggingface", "reason": "Move Hugging Face out of AI"}]
        changes, ops = build_changes(self.root, cfg)
        self.assertIsNone(changes["AI/huggingface"])
        self.assertEqual(changes["Repository/huggingface"], b"huggingface.co\nhf.co\nhf.space\n")
        self.assertIn("move-source", [op["action"] for op in ops])

    def test_rule_compaction_only_removes_target_equivalent_redundancy(self):
        lines = [
            "# keep comments",
            "example.com",
            "example.com",
            "api.example.com",
            "api.other.com",
            "other.com",
            "DOMAIN,exact.other.com,OTHER",
            "DOMAIN-SUFFIX,other.com,OTHER",
            "DOMAIN-KEYWORD,example,AI",
            "- DOMAIN-SUFFIX,profile.example,AI",
            "- DOMAIN-SUFFIX,child.profile.example,AI",
        ]
        compacted, removed = compact_rule_lines(lines, "AI")
        self.assertEqual(compacted, [
            "# keep comments",
            "example.com",
            "other.com",
            "DOMAIN-SUFFIX,other.com,OTHER",
            "DOMAIN-KEYWORD,example,AI",
            "- DOMAIN-SUFFIX,profile.example,AI",
        ])
        self.assertEqual(removed, {"covered-descendant": 4, "duplicate": 1})

    def test_ordered_rule_compaction_only_removes_later_unreachable_domains(self):
        lines = [
            "rules:",
            "- DOMAIN-SUFFIX,ads.example,REJECT",
            "- DOMAIN-SUFFIX,ads.example,DIRECT",
            "- DOMAIN-KEYWORD,openai,OpenAI",
            "- DOMAIN-SUFFIX,api.openai.com,OpenAI",
            "- DOMAIN-SUFFIX,parent.example,DIRECT",
            "- DOMAIN-SUFFIX,child.parent.example,Google",
            "- DOMAIN-SUFFIX,uncovered.example,Google",
            "- DOMAIN-SUFFIX,parent.uncovered.example,DIRECT",
            "- IP-CIDR,192.0.2.0/24,DIRECT",
            "- MATCH,国际通用",
        ]
        compacted, removed, removed_by_target = compact_ordered_rule_lines(lines)
        self.assertEqual(compacted, [
            "rules:",
            "- DOMAIN-SUFFIX,ads.example,REJECT",
            "- DOMAIN-KEYWORD,openai,OpenAI",
            "- DOMAIN-SUFFIX,parent.example,DIRECT",
            "- DOMAIN-SUFFIX,uncovered.example,Google",
            "- IP-CIDR,192.0.2.0/24,DIRECT",
            "- MATCH,国际通用",
        ])
        self.assertEqual(removed, {
            "covered-by-keyword": 1,
            "covered-by-parent": 2,
            "duplicate-suffix": 1,
        })
        self.assertEqual(removed_by_target, {
            "DIRECT": {"ads.example", "parent.uncovered.example"},
            "Google": {"child.parent.example"},
            "OpenAI": {"api.openai.com"},
        })

    def test_proxy_group_transform_applies_policy_and_is_idempotent(self):
        lines = (
            "proxy-groups:\n"
            "- name: Google\n"
            "  type: select\n"
            "  proxies:\n"
            "  - DIRECT\n"
            "- name: DeepSeek\n"
            "  type: select\n"
            "  proxies:\n"
            "  - AI\n"
            "- name: 美国节点\n"
            "  type: select\n"
            "  filter: US\n"
            "  exclude-filter: 3x|6x\n"
            "  include-all: true\n"
            "prepend-rules:\n"
            "- MATCH,国际通用\n"
        ).splitlines()
        spec = {
            "remove_groups": ["DeepSeek"],
            "add_proxies": [{"name": "Google", "add": ["家宽组"]}],
            "regional": {
                "groups": ["美国节点"],
                "type": "url-test",
                "url": "https://www.gstatic.com/generate_204",
                "interval": "300",
                "tolerance": "50",
                "include-all": "true",
            },
            "node_name_exclusion": REGION_NODE_EXCLUSION,
            "node_name_exclusion_replace": ["3x|6x"],
        }
        transformed = transform_proxy_groups(lines, spec)
        text = "\n".join(transformed)
        self.assertNotIn("- name: DeepSeek", text)
        self.assertIn("- name: Google\n  type: select\n  proxies:\n  - DIRECT\n  - 家宽组", text)
        self.assertIn("- name: 美国节点\n  type: url-test", text)
        self.assertIn("url: https://www.gstatic.com/generate_204", text)
        self.assertIn(f"exclude-filter: {REGION_NODE_EXCLUSION}", text)
        self.assertNotIn("3x|6x", text)
        self.assertEqual(transform_proxy_groups(transformed, spec), transformed)

    def test_region_node_filter_excludes_every_multiplier_above_one(self):
        excluded = [
            "US-2x", "US-3X", "JP-6x", "SG-9x", "US-10x",
            "US-1.5倍", "US×3", "US-x12", "美国双倍", "美国十倍",
        ]
        retained = ["US-1x", "US-1倍", "US-1.0x", "US-10Mbps", "US-Premium"]
        for name in excluded:
            self.assertIsNotNone(re.search(REGION_NODE_EXCLUSION, name, re.IGNORECASE), name)
        for name in retained:
            self.assertIsNone(re.search(REGION_NODE_EXCLUSION, name, re.IGNORECASE), name)

    def test_source_move_removes_old_expanded_target_and_keeps_repository_copy(self):
        (self.root / "AI").mkdir()
        (self.root / "Repository").mkdir()
        (self.root / "profiles").mkdir()
        (self.root / "AI" / "huggingface").write_text("huggingface.co\n", encoding="utf-8")
        (self.root / "Repository" / "huggingface").write_text("huggingface.co\n", encoding="utf-8")
        (self.root / "profiles" / "ProRules.yaml").write_text(
            "rule-providers:\n  repository_huggingface:\n    type: http\n"
            "proxy-groups:\n  - name: Test\n"
            "prepend-rules:\n- RULE-SET,reject,REJECT\n- RULE-SET,repository_huggingface,Developer\n",
            encoding="utf-8",
        )
        (self.root / "profiles" / "ProRules-rules.yaml").write_text(
            "proxy-groups:\n- name: Test\nrules:\n"
            "- DOMAIN-KEYWORD,old,AI\n"
            "- DOMAIN-SUFFIX,huggingface.co,AI\n"
            "- DOMAIN-SUFFIX,huggingface.co,Developer\n"
            "- DOMAIN-SUFFIX,anchor.example,DIRECT\n"
            "- MATCH,国际通用\n",
            encoding="utf-8",
        )
        cfg = self.config()
        cfg["source_moves"] = [{"source": "AI/huggingface", "target": "Repository/huggingface", "old_target": "AI"}]
        cfg["profile_updates"] = {
            "enabled": True,
            "provider_profile": "profiles/ProRules.yaml",
            "expanded_profile": "profiles/ProRules-rules.yaml",
            "remove_provider_keys": [],
            "file_targets": {"Repository/huggingface": "Developer"},
            "add_providers": [],
            "add_prepend_rules": [],
            "expanded_ai_insert_before": "- DOMAIN-SUFFIX,anchor.example,DIRECT",
        }
        cfg["rule_precedence"]["ai_targets"] = []
        expanded = edit_profile_text(self.root, cfg)["profiles/ProRules-rules.yaml"].decode("utf-8")
        self.assertNotIn("huggingface.co,AI", expanded)
        self.assertIn("huggingface.co,Developer", expanded)

    def test_configured_unused_source_is_removed(self):
        (self.root / "gfw").write_text("unused.example\n", encoding="utf-8")
        cfg = self.config()
        cfg["source_removals"] = [{"path": "gfw", "reason": "Profile no longer references this source."}]
        changes, ops = build_changes(self.root, cfg)
        self.assertIsNone(changes["gfw"])
        self.assertIn("remove-source", [op["action"] for op in ops])

    def test_missing_ai_anchor_falls_back_to_first_direct_rule(self):
        (self.root / "profiles").mkdir()
        (self.root / "profiles" / "ProRules.yaml").write_text(
            "rule-providers:\n  ai_demo:\n    type: http\n"
            "proxy-groups:\n- name: Test\n"
            "prepend-rules:\n- RULE-SET,reject,REJECT\n- RULE-SET,ai_demo,AI\n",
            encoding="utf-8",
        )
        (self.root / "profiles" / "ProRules-rules.yaml").write_text(
            "proxy-groups:\n- name: Test\nrules:\n"
            "- DOMAIN-KEYWORD,old,AI\n"
            "- DOMAIN-SUFFIX,anchor.example,DIRECT\n- MATCH,国际通用\n",
            encoding="utf-8",
        )
        cfg = self.config()
        cfg["domain_ownership"] = [{
            "domain": "ai.example",
            "owner_file": "AI/demo",
            "target": "AI",
            "write_owner": True,
            "decision": "retain",
        }]
        cfg["profile_updates"] = {
            "enabled": True,
            "provider_profile": "profiles/ProRules.yaml",
            "expanded_profile": "profiles/ProRules-rules.yaml",
            "remove_provider_keys": [],
            "file_targets": {},
            "add_providers": [],
            "add_prepend_rules": [],
            "expanded_ai_insert_before": "- DOMAIN-SUFFIX,removed-anchor.example,DIRECT",
        }
        cfg["rule_precedence"]["ai_targets"] = ["AI"]
        expanded = edit_profile_text(self.root, cfg)["profiles/ProRules-rules.yaml"].decode("utf-8")
        self.assertIn(
            "- DOMAIN-SUFFIX,ai.example,AI\n- DOMAIN-SUFFIX,anchor.example,DIRECT",
            expanded,
        )


if __name__ == "__main__":
    unittest.main()
