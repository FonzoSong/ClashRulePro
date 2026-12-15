# ClashRulePro 规则集重构

本项目提供配置驱动的 Clash/Mihomo 规则集处理工具，并可导出可导入 Shadowrocket 的完整 `.conf` 配置。业务归属、关键字、优先级、review 决策和冲突处理都写在 [config.json](tools/ruleset_manager/config.json)；Python 只按配置扫描、合并、清理、排序、备份、回滚和生成报告。

## 交付内容

- [ruleset_manager.py](tools/ruleset_manager/ruleset_manager.py)：审计、分析、计划、执行、验证和回滚，并按配置导出独立 Shadowrocket 配置。
- [config.json](tools/ruleset_manager/config.json)：当前规则集的实际语义配置，包含白名单、逐域名归属、AI 清单、关键字、后缀、CIDR、冲突与优先级。
- [config.template.json](tools/ruleset_manager/config.template.json)：从零建立规则集配置的安全模板，清理与 profile 写入默认关闭。
- [analysis/](analysis/)：原始规则统计、域名归属矩阵、review 映射、冲突与未决项。
- [reports/](reports/)：变更计划、执行报告、JSONL 日志与验收结果。
- [analysis/semantic-decisions.md](analysis/semantic-decisions.md)：本轮归属、关键字、冲突与优先级决定。
- [reports/pre-change.md](reports/pre-change.md) / [reports/post-change.md](reports/post-change.md)：前后快照与执行结果。
- [docs/SHADOWROCKET.md](docs/SHADOWROCKET.md)：Shadowrocket 导出格式、策略映射与限制。
- [ProRules-shadowrocket.conf](profiles/ProRules-shadowrocket.conf)：生成的 Shadowrocket 完整配置；[导出计数](reports/shadowrocket-export.json)记录规则数、策略组和省略类型。
- [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)：验收测试命令与标准。

规则源目录白名单包括 `Apple`、`Cloud`、`Developer`、`Google`、`Media`、`Microsoft`、`Payment`、`Repository`、`review`，并保留 `AI` 目录以满足任务单单独要求的 AI 规则优先级。`direct` 和 `reject` 是活动的根级全局规则文件。原根级 `gfw` provider 和规则已从 profile 移除，未引用的源文件也由配置显式清理，变更前的完整内容保留在备份中；未匹配流量由 `MATCH` 处理。项目文档、工具、报告和 `profiles/` 不是待清理规则目录。

`rule_compaction` 会删除同目标重复项和已被父级后缀覆盖的子域。profile 还会按实际规则顺序删除后续不可达项，例如已被更早的 `REJECT`、父级后缀或 `DOMAIN-KEYWORD` 命中的规则；这样减少规则数量时不会改变有效路由。

`shadowrocket_export` 配置 `[General]`、`[Proxy]`、`[Proxy Group]`、`[Rule]` 和 `[MITM]` 内容。导出的分类策略组默认选择 `PROXY`，`Apple` 和 `Microsoft` 默认选择 `DIRECT`，也可在 Shadowrocket 中手动切换；配置不包含服务器节点，节点由 Shadowrocket 订阅或本地节点提供。新增 `export-shadowrocket` 命令只写配置文件和计数报告，不触碰规则源。

## 环境

Python 3.10+，仅使用标准库。测试使用 `unittest`。

## 使用

从项目目录运行：

```bash
# 只审计并生成 analysis/ 文件
python3 tools/ruleset_manager/ruleset_manager.py audit

# 语义分析清单与冲突
python3 tools/ruleset_manager/ruleset_manager.py analyze

# 默认 dry-run，生成处理计划和报告，不改规则文件
python3 tools/ruleset_manager/ruleset_manager.py plan

# 显式执行 config.json 中的变更；执行前备份所有被改动或删除的文件
python3 tools/ruleset_manager/ruleset_manager.py apply --apply

# 校验归属互斥、AI 规则顺序与父子域覆盖
python3 tools/ruleset_manager/ruleset_manager.py verify

# 只重新生成 Shadowrocket 配置和导出计数
python3 tools/ruleset_manager/ruleset_manager.py export-shadowrocket

# 回滚指定备份
python3 tools/ruleset_manager/ruleset_manager.py rollback --restore .ruleset-backup/<备份时间戳>
```

常用参数：

- `--root PATH`：规则集根目录，默认当前目录。
- `--config PATH`：配置文件，默认工具旁的 `config.json`。
- `--backup-dir PATH`：备份根目录，默认 `.ruleset-backup/`。
- `--report-dir PATH`：报告根目录，默认 `reports/`。
- `--dry-run`：强制报告模式。
- `--apply`：唯一允许执行删除、覆盖和移动的开关。`apply` 子命令缺少该参数会拒绝执行。
- `--verbose`：保留的详细输出开关。

例如：

```bash
python3 tools/ruleset_manager/ruleset_manager.py plan --root /path/to/rules --config /path/to/config.json
python3 tools/ruleset_manager/ruleset_manager.py apply --apply --backup-dir /path/to/backups --report-dir /path/to/reports
```

## 备份与回滚

执行前，工具将变更路径复制到 `.ruleset-backup/<UTC时间戳>/` 并写入 `manifest.json`。清理、移动、新建、覆盖都记录在清单中。回滚命令按清单恢复原文件并移除执行时新建的文件。备份目录应与规则源一起保留，直到变更确认完成。

## 语义配置

`domain_ownership` 是精确域名归属与冲突处理表；`file_ownership` 给每个当前规则文件记录服务、目录和理由。`keyword_rules`、`suffix_rules`、`cidr_rules` 含输出类型、目标和 priority。数值越小，生成顺序越靠前。AI 规则与普通父域的覆盖关系保存在 `parent_child_conflicts` 并由 `rule_precedence` 核对。

review 逐行映射必须配置具体 `source`、`line` 和 `target`。未映射内容会保留在 `review/`；不允许默认猜测目标。CIDR 只按 `IP-CIDR` / `IP-CIDR6` 处理，不能进入域名关键字流程。

## 当前审计限制

当前工作区没有历史 `review/` 源文件。旧报告记载有 24,958 行 review，其中 19,419 行曾通过默认目标进入 `gfw`；报告引用的旧 worktree 备份当前也不存在。因此这些历史行无法重新逐行复核，相关限制已记入 `analysis/unresolved.csv`。当前在审计中发现的 Discord Google Storage 上传域名已转入 `review/unresolved`，没有被静默归入 Google。

当前工作区也没有 `applications`、`cncidr`、`lancidr`、`private`、`telegramcidr` 这五个源文件。配置已包含到 `direct` 与 `Media/telegram` 的类型保真转换规则；现有 `direct` 有 98 条 `PROCESS-NAME` 且没有 CIDR，`Media/telegram` 有 12 条 CIDR，但由于源文件缺失，无法证明来源完整或重新比较遗漏项。此限制记录在 `analysis/unresolved.csv`。补回源文件后，先运行 `plan` 审阅差异，再显式运行 `apply --apply`。

删除重复空文件后，仓库内 profile 引用已更新；仓库外可能存在订阅这些原始路径的配置，当前无法从本仓库枚举，发布前应检查外部消费者。执行前备份保留已删除文件的原始内容。

旧执行报告 [docs/CHANGE_REPORT-APPLY-20261207.md](docs/CHANGE_REPORT-APPLY-20261207.md) 仅作历史记录；本次变更以 `reports/` 下的新报告和实际备份清单为准。
