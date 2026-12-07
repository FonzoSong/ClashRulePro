# 处理后快照

执行时间：2026-12-07 UTC。实际执行报告：[latest-change-report.md](latest-change-report.md)；备份清单：`../.ruleset-backup/20261207T111012293981Z/manifest.json`。

| 指标 | 处理后 |
|---|---:|
| 规则文件 | 91 |
| 规则记录 | 352,432 |
| DOMAIN-SUFFIX | 346,892 |
| IPv4 CIDR | 4,157 |
| IPv6 CIDR | 1,285 |
| PROCESS-NAME | 98 |
| 互斥业务目录重复 | 0 |
| 当前 review 未决行 | 1 |
| 生成的关键字规则 | 41 |
| 生成的完整域名规则 | 20 |
| 生成的 CIDR 规则 | 12 |

## 执行记录

- 处理计划涉及 19 个文件路径、187 个操作：167 条重复移除、8 条归属移动、9 个空文件删除、1 份规则生成、2 个 profile 顺序更新。
- 建立 `AI/copilot` 和 `review/unresolved`；删除三个 AI 空占位文件及仅含重复项的业务文件；更新重复规则所在文件、direct、生成文件和两个 profile。
- AI 关键字与 AI provider 已排在普通 provider 前；当前配置的 24 组父子域关系验证通过。完整结果见 [ai-priority.md](../analysis/ai-priority.md)。
- `Media/telegram` 保留 12 条 CIDR。`direct` 有 98 条 `PROCESS-NAME`，当前未发现 CIDR 行。
- 已配置的自动检查通过；[verification.md](verification.md) 同时列出 6 条历史、源文件、待归类和外部路径 warning。
- apply 使用工具 v1.0.0；之后将重复 dry-run 和无 `--apply` 拒绝路径修正为 v1.0.1，规则数据未变，当前 `plan` 返回 0 个文件变更。

## 未完成的来源对账

五个集成源文件 `applications`、`cncidr`、`lancidr`、`private`、`telegramcidr` 均缺失。因此无法重新执行源到 target 的完整转换或证明没有遗漏；target 仅能按当前格式和数量验收。历史 review 行及仓库外 raw URL 消费者也无法复核。详见 [semantic-decisions.md](../analysis/semantic-decisions.md) 和 [unresolved.csv](../analysis/unresolved.csv)。
