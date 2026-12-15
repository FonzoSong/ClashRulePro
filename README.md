# ClashRulePro

项目以一份共享路由模型生成三类 URL 规则配置：Shadowrocket、Clash/Mihomo provider 片段，以及 Clash `rules` 配置。代理组、规则源、策略映射和规则顺序统一维护在 [config/routing.json](config/routing.json)。

## 输出文件

- [profiles/ProRules-shadowrocket.conf](profiles/ProRules-shadowrocket.conf)：Shadowrocket 完整配置，含共享的 48 个代理组和规则集 URL 引用。
- [profiles/ProRules.yaml](profiles/ProRules.yaml)：Clash/Mihomo 片段，含 `rule-providers`、`proxy-groups` 和 `prepend-rules`。
- [profiles/ProRules-rules.yaml](profiles/ProRules-rules.yaml)：Clash/Mihomo `rules` 配置，使用相同的 provider、代理组和路由映射。

Clash 配置使用 Mihomo HTTP rule provider。SR 生成器将纯域名清单转换为 `DOMAIN-SET`，将带类型的清单转换为 `RULE-SET`。三类配置共享相同的规则顺序和目标组名。

## 生成与校验

需要 Python 3.10+ 和 PyYAML：

```bash
python3 -m pip install -r requirements.txt

python3 tools/profilegen/build_shadowrocket.py
python3 tools/profilegen/build_clash.py
python3 tools/profilegen/build_clashrule.py

# 校验输出，不写入文件
python3 tools/profilegen/build_shadowrocket.py --check
python3 tools/profilegen/build_clash.py --check
python3 tools/profilegen/build_clashrule.py --check
```

三个入口都可独立重复运行；内容没变时不会重写文件。加 `--check-urls` 可通过 HTTPS 检查外部规则源。仓库内路径会先做本地文件校验；将更新发布到 `main` 后，可用 `--check-repository-urls` 检查对应的 GitHub raw URL。

详细维护流程和兼容性说明见 [docs/MAINTENANCE.md](docs/MAINTENANCE.md)。

## 规则与路由模型

- `rule_sets` 声明规则源路径、Clash behavior、缓存路径和 Shadowrocket 表示方式。
- `routes` 声明规则集到策略的有序映射，并以最后一条 `MATCH` 兜底。目标可以是任一代理组，或 `DIRECT`、`PROXY`、`REJECT`。
- `proxy_groups` 是唯一的代理组模型。SR 的过滤、测速参数和组类型由同一模型转换生成。
- `rulesets/keywords/` 和 `rulesets/repository/` 保存维护中的规则集源数据。`rulesets/generated/` 下的 SR 兼容清单由脚本生成，修改来源后应重新运行生成器。

配置不包含节点凭据或代理节点。请在 Shadowrocket 中添加节点或加载订阅；生成的策略组会供订阅节点选择。

## 旧规则审计工具

`tools/ruleset_manager/ruleset_manager.py` 仍可用于规则源盘点和语义审计。三类配置改由 `tools/profilegen/build_*.py` 维护。旧 `export-shadowrocket` 命令保留为新 SR 生成器的兼容入口；旧的 profile 改写开关已关闭，避免把 URL 配置重新展开成内嵌规则列表。
