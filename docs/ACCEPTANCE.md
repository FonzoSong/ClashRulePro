# 验收测试说明

## 一键验证

```bash
python3 -m unittest discover -s tools/ruleset_manager/tests -v
python3 tools/ruleset_manager/ruleset_manager.py audit
python3 tools/ruleset_manager/ruleset_manager.py plan
python3 tools/ruleset_manager/ruleset_manager.py verify
```

`plan` 默认是 dry-run。实际改动必须显式运行：

```bash
python3 tools/ruleset_manager/ruleset_manager.py apply --apply
```

## 自动化覆盖

当前单元测试覆盖：

- DOMAIN 与 CIDR 解析隔离、IPv4/IPv6 CIDR 类型完整保留；
- 关键字、后缀和 CIDR 按配置 priority 稳定排序；
- 配置列出的唯一归属清理重复项；
- review 只合并显式配置的行，未映射行继续留在 review；
- applications / cncidr / Telegram 类型整合，不把 CIDR 改成域名；
- 空文件和白名单外规则路径计划清理；
- apply 备份与 rollback 恢复，以及执行中创建文件的移除；
- 符号链接保护、非法 CIDR 拒绝、目标仍在 review 时拒绝合并；
- 互斥目录出现重复归属时 verify 失败。

测试在临时目录执行，不修改真实规则集。

## 真实规则集验收

`audit` / `analyze` 写出：

- `analysis/audit.json`：文件、行、规则类型及历史 review 来源信息；
- `analysis/domain-ownership.csv`：每条域名记录的服务、目录、目标、priority、决策和理由；
- `analysis/review-ownership.csv`：review 当前逐行归属映射；
- `analysis/conflicts.csv`：精确重复和父子域覆盖；
- `analysis/ai-priority.md`：从 profile 实际引用顺序检查关键字、AI provider 和父域规则。

执行后检查：

1. `reports/verification.md` 显示 PASS；未决源文件、历史 review 与外部路径风险作为 warning 明列。
2. `reports/latest-change-report.md` 与 `.ruleset-backup/<时间戳>/manifest.json` 对应。
3. `profiles/ProRules.yaml` 中 AI 关键字和 AI provider 排在普通业务 provider 前。
4. `profiles/ProRules-rules.yaml` 中 AI 精确规则在相交父域后缀之前。
5. CIDR 仍是 `IP-CIDR` / `IP-CIDR6`；`direct` 仍包含 classical 行。
6. `review/unresolved` 中的内容不会出现在 Google 等活动业务目录。
7. profile 不再有 `gfw` provider 或指向 `国际通用` 的展开规则，且最后保留 `MATCH,国际通用`。
8. Shadowrocket 输出保留配置支持的域名/CIDR 类型，使用 `FINAL` 作为兜底，并在 sidecar 报告中列出省略的 PROCESS-NAME 数量。

历史 review 源文件和旧备份缺失是可复现性限制，会保留在审计记录中；这不能由自动测试证明为已逐行复核。

当前 `applications`、`cncidr`、`lancidr`、`private`、`telegramcidr` 源文件也不在工作区。验收时应确认配置转换器保留 PROCESS-NAME、DOMAIN 与 CIDR 类型，并确认现有 `Media/telegram` 12 条 CIDR 保留；源文件缺失期间不能宣称已完成逐条来源对账。
