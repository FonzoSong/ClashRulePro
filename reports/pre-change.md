# 处理前快照

本快照取自本轮 apply 前的规则目录扫描与语义审阅，旧 review 源文件在该快照中已不可用。

| 指标 | 处理前 |
|---|---:|
| 规则文件 | 98 |
| 规则记录 | 352,591 |
| DOMAIN-SUFFIX | 347,051 |
| IPv4 CIDR | 4,157 |
| IPv6 CIDR | 1,285 |
| PROCESS-NAME | 98 |
| 跨业务目录精确重复域名 | 148 |
| 空文件 | 9 |
| AI 目录空占位文件 | 3 |

## 主要问题

- Azure、Cloudflare、Apple Music、Google Cloud、Replit 等规则在多个业务目录重复。
- AI 目录有 7 条 Microsoft Copilot 域名仍在 Microsoft 业务 provider 下；AI 规则和通用父域的命中顺序需要修正。
- AI 与 direct 有重复目标记录；`discord-attachments-uploads-prd.storage.googleapis.com` 的真实服务归属无法从规则内容确定。
- 旧报告记录过 24,958 行 review，但对应源文件及旧备份已缺失，无法重新审阅。
- `applications`、`cncidr`、`lancidr`、`private`、`telegramcidr` 输入源当前不可用；对既有 target 的记录无法逐条追溯。

## 解释

这是执行前目录扫描，不包含不可用的历史 review 行。冲突数量描述的是互斥业务目录间的精确重复；根级 `direct`、`reject`、`gfw` 全局控制列表不参与业务目录互斥计数。
