# ruleset_manager

标准库实现的配置驱动工具。语义决策只存在于 `config.json`；代码不判断域名重要性、不抽取关键词、不猜 review 目标，也不决定目录优先级。

## Commands

```bash
python3 tools/ruleset_manager/ruleset_manager.py audit
python3 tools/ruleset_manager/ruleset_manager.py analyze
python3 tools/ruleset_manager/ruleset_manager.py plan
python3 tools/ruleset_manager/ruleset_manager.py apply --apply
python3 tools/ruleset_manager/ruleset_manager.py verify
python3 tools/ruleset_manager/ruleset_manager.py rollback --restore .ruleset-backup/<timestamp>
python3 tools/ruleset_manager/ruleset_manager.py export-shadowrocket
```

`audit`, `analyze`, and `plan` are read-only with respect to rule sources. `apply` without `--apply` exits with an error. Before applying, each changed, created, or deleted path is recorded in a manifest and copied to the backup tree. `rollback` restores those paths.

## Configuration sections

- `scope`, `cleanup`: input roots, protected project files, empty-file handling and whitelist.
- `file_ownership`, `domain_ownership`, `ai_domain_inventory`: reviewed category/service assignments and reasons.
- `review_merge_map`: exact source file + line number + target mappings; unmapped lines stay in review.
- `reject_rules`, `direct_integrations`, `media_telegram`, `integrations`: source-to-target mechanics.
- `keyword_rules`, `suffix_rules`, `cidr_rules`: output records with type, target, order, and priority.
- `ai_priority`, `parent_child_conflicts`, `rule_precedence`, `profile_updates`: AI service priority and exact generated-profile edits.
- `backup`, `reports`, `verification`: output locations and checks.
- `shadowrocket_export`: standalone Shadowrocket sections, explicit policy-name mapping, `MATCH` to `FINAL` conversion, custom policy groups, and per-type omission report.

`export-shadowrocket` writes only the configured `.conf` profile and count report. The profile includes `[General]`, `[Proxy]`, `[Proxy Group]`, `[Rule]`, and `[MITM]`; it does not include server credentials, so nodes must come from Shadowrocket subscriptions or be added in the app. Custom routing policies are selectable `PROXY`/`DIRECT` groups, with `Apple` and `Microsoft` defaulting to `DIRECT` to match the source profile.

JSON is used to avoid a YAML runtime dependency. Every entry is reviewable and editable by hand.

`config.template.json` is a safe schema starting point. Its cleanup and profile writes are disabled, and semantic lists are empty. Populate semantic ownership and target choices before enabling destructive operations. `config.json` is the curated configuration for this repository snapshot.

## Safety properties

- CIDR parsing is distinct from domain parsing and address-family mismatches fail closed.
- A rule merge target inside `review/` is rejected.
- Unknown review lines remain in the source file.
- Direct and Telegram integrations preserve configured rule types.
- Symlink paths are refused.
- Backups include prior file bytes and created/deleted path state.
- `verify` checks exclusive business ownership, AI category exclusivity, provider ordering, configured parent/child rule ordering, and required files.
