# ruleset_manager

此工具继续负责规则源盘点、语义审查和备份/回滚。三类 URL profile 由 `tools/profilegen/` 下的独立入口生成，共享数据源为 `config/routing.json`。

## Commands

```bash
python3 tools/ruleset_manager/ruleset_manager.py audit
python3 tools/ruleset_manager/ruleset_manager.py analyze
python3 tools/ruleset_manager/ruleset_manager.py plan
python3 tools/ruleset_manager/ruleset_manager.py verify
python3 tools/ruleset_manager/ruleset_manager.py rollback --restore .ruleset-backup/<timestamp>

# 兼容入口：调用当前 SR 生成器
python3 tools/ruleset_manager/ruleset_manager.py export-shadowrocket
```

`config.json` 中旧的 `profile_updates` 和 `shadowrocket_export` 开关已关闭，避免源管理器将 URL profile 改写成内嵌规则。`export-shadowrocket` 命令会调用 `tools/profilegen/build_shadowrocket.py`。

`apply --apply` 仍会执行源管理器配置中的规则源修改。使用前请先审阅计划和配置；profile 生成不属于该命令。

## Configuration sections

- `scope`、`cleanup`：源目录、受保护项目文件、空文件处理和白名单。
- `file_ownership`、`domain_ownership`、`ai_domain_inventory`：已审查的类别/服务归属与理由。
- `review_merge_map`：精确到源文件和行号的映射；未映射行继续留在 review。
- `reject_rules`、`direct_integrations`、`media_telegram`、`integrations`：源到目标的处理方式。
- `keyword_rules`、`suffix_rules`、`cidr_rules`：带类型、目标、顺序和优先级的审计记录。
- `ai_priority`、`parent_child_conflicts`、`rule_precedence`：语义审查及路由顺序元数据。
- `backup`、`reports`、`verification`：源管理器输出目录和检查设置。

独立 profile 生成器的操作说明见[维护文档](../../docs/MAINTENANCE.md)。
