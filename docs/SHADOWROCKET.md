# Shadowrocket 规则导出

配置中启用 `shadowrocket_export` 后，`plan` 会显示输出差异；只有执行 `apply --apply` 才会写入：

- `profiles/ProRules-shadowrocket.conf`：可合并到 Shadowrocket 配置 `[Rule]` 段的规则片段。
- `reports/shadowrocket-export.json`：导出数量、策略名和按类型省略数量。

该文件只提供规则段，不是完整的 Shadowrocket 配置。仓库没有代理节点或 Shadowrocket 策略组定义；`shadowrocket_export.policy_map` 默认沿用当前目标名。使用前请确认活动配置中存在这些策略名，或在 JSON 中将它们映射到实际名称。

导出器保留 `DOMAIN-SUFFIX`、`DOMAIN-KEYWORD`、`IP-CIDR`、`IP-CIDR6` 的类型和参数。配置中的 `MATCH` 兜底转换为 Shadowrocket 的 `FINAL` 并置于末尾。`PROCESS-NAME` 在此 iOS 输出中省略，计数写入 sidecar；Clash/Mihomo 源 profile 中的记录不变。可参考 [Shadowrocket 规则类型与 FINAL 示例](https://github.com/IvanSolis1989/Smart-Config-Kit/blob/main/Shadowrocket/REFERENCE-shadowrocket.md)。

更新导出：

```bash
python3 tools/ruleset_manager/ruleset_manager.py plan
python3 tools/ruleset_manager/ruleset_manager.py apply --apply
python3 tools/ruleset_manager/ruleset_manager.py verify
```
