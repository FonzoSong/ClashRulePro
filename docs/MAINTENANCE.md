# 配置维护说明

## 唯一数据源

修改 [config/routing.json](../config/routing.json) 来调整规则源、刷新间隔、代理组、规则策略或优先顺序。生成器只编译这份模型，不会根据文件夹名推测目标策略。

规则内容存放在规则源文件中，不写入生成后的 profile。当前规则源包括：

- 仓库根目录和 `AI/`、`Apple/`、`Cloud/`、`Developer/`、`Google/`、`Media/`、`Microsoft/`、`Payment/` 下的现有纯域名及 typed 清单。
- `rulesets/keywords/` 下的关键字规则集。
- `rulesets/repository/` 下的 registry 和 repository 域名清单。
- `direct` 与 `Media/telegram`。SR 生成器会将它们转换为 `rulesets/generated/shadowrocket/` 下的 typed 清单。

不要手工编辑生成的 profile 或 SR 转换清单。修改规则源或 `config/routing.json` 后，运行三个生成器。

## 代理组和路由约定

`proxy_groups` 是 Clash 和 SR 共用的代理组模型。代理组名属于路由接口；增加规则源或修改目标时应保持名称稳定。`routes` 中的每项都必须引用已声明的规则集，以及已声明代理组或内置策略。规则从上往下匹配，最后保留 `MATCH` 兜底。

Clash provider 使用 `domain`、`classical` 或 `ipcidr` behavior。Shadowrocket 对纯域名清单使用 `DOMAIN-SET`，对带类型规则清单使用 `RULE-SET`。SR 转换器会把 Clash 节点过滤条件编译为 `policy-regex-filter`，保留显式策略顺序，并将 `url-test`、`fallback`、`load-balance`、`random` 映射为 SR 对应的组类型。当前共享模型使用 `select` 和 `url-test`。

[GMOogway Shadowrocket 配置文档](https://github.com/GMOogway/shadowrocket-rules/blob/master/docs/01.shadowrocket_configure.md)说明了这些组类型、`policy-regex-filter`、`RULE-SET` 和 `DOMAIN-SET`。Mihomo provider 字段和规则格式见[规则集文档](https://wiki.metacubex.one/en/config/rule-providers/)及[规则内容格式](https://wiki.metacubex.one/en/config/rule-providers/content/)。

## 命令

安装唯一的第三方生成依赖：

```bash
python3 -m pip install -r requirements.txt
```

分别生成 Shadowrocket、Clash provider 片段和 Clash rules 配置：

```bash
python3 tools/profilegen/build_shadowrocket.py
python3 tools/profilegen/build_clash.py
python3 tools/profilegen/build_clashrule.py
```

三个入口都会更新 SR direct 和 Telegram 转换清单。以下命令会解析 YAML/INI 结构、检查路由及组引用、本地规则源和文件同步状态，不写入文件：

```bash
python3 tools/profilegen/build_shadowrocket.py --check
python3 tools/profilegen/build_clash.py --check
python3 tools/profilegen/build_clashrule.py --check
```

联网时检查外部上游源：

```bash
python3 tools/profilegen/build_clash.py --check-urls
```

将新增规则源和生成清单发布到 `main` 后，检查仓库自己的 raw URL：

```bash
python3 tools/profilegen/build_clash.py --check-repository-urls
```

仓库当前为公开仓库，但本地修改在发布前不会出现在 GitHub raw 地址上。

## 兼容性说明

- 旧 profile 指向 `FonzoSong/domain-sets-by-vendor`，GitHub API 当前返回 404。现存本地规则源已改为使用公开的 `FonzoSong/ClashRulePro/main`。七个缺失的 Repository 源改用 `blackmatrix7/ios_rule_script` 的 Shadowrocket 清单；另外九个缺失的 package/repository 列表补为 `rulesets/repository/` 下的小型本地清单；`Repository/huggingface` 保持本地。应随服务域名变化继续审查这些清单。
- `direct` 含 98 条 `PROCESS-NAME` 规则，Shadowrocket 文档列出的规则类型不包含该匹配方式。SR direct 清单只省略这 98 条，并保留可表达的域名和 CIDR；Clash 继续通过 `classical` behavior 使用完整来源。
- Telegram 来源是纯 IPv4/IPv6 CIDR。SR 输出将其转换为 `IP-CIDR` 和 `IP-CIDR6` typed 规则，并加 `no-resolve`；Clash 继续使用 `ipcidr` provider。
- Shadowrocket 使用自己的正则策略过滤和组调度机制。`load-balance` 会映射为 SR 原生组类型，但 Clash 客户端特有的负载算法可能没有完全相同的 SR 参数。当前代理组仅使用 `select` 和 `url-test`，不受该限制影响。
- profile 引用本仓库 `main` 分支和外部公开规则源。发布配置时，应同时发布源清单、生成后的 SR 资产和 profile，避免 raw URL 指向尚不存在的文件。

## 旧规则管理器

`tools/ruleset_manager/` 的源盘点器与 profile 生成分开维护。其旧的 profile 改写和内嵌式 Shadowrocket 导出开关已在 `config.json` 中关闭；`export-shadowrocket` 保留为 `build_shadowrocket.py` 的兼容入口。profile 修改请使用三个 `profilegen` 脚本，旧管理器继续负责自身的审计和 review 工作。

旧规则审计当前没有阻断项，但会报告六条历史或源数据警告：历史 review 导出缺失，无法逐行复核；Discord 上传主机仍保留在 review；关键字清单暂不包含 `codex`、`deepseek`、`oai`、`llama` 等不支持或过宽的候选词；`direct` 和 `reject` 继续作为全局列表使用，旧 `gfw` 列表不再参与路由；部分只用于去重的 provider 文件可能仍被仓库外使用者引用；旧集成源 `applications`、`cncidr`、`lancidr`、`private`、`telegramcidr` 缺失。这些警告早于本次 profile 生成器重构；新生成器只校验 `config/routing.json` 声明的来源。
