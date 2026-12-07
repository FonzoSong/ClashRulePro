# 本轮语义决策记录

本文件记录由智能体完成的域名归属、关键字取舍、冲突处理和优先级决策。脚本只读取这些结构化决定，不从域名文本中推断服务类别或关键字。

## 范围与证据

- 处理前扫描到 98 个规则文件、352,591 条记录：347,051 条 `DOMAIN-SUFFIX`、4,157 条 IPv4 CIDR、1,285 条 IPv6 CIDR、98 条 `PROCESS-NAME`。
- 当前 profile 和规则文件作为归属证据；配置中的 `file_ownership`、`domain_ownership`、`ai_domain_inventory`、`keyword_rules`、`suffix_rules`、`cidr_rules` 保存具体决定。
- 任务单的目录白名单未列出 `AI`，但另有要求保留并提升 AI 目录规则。为满足该专门要求，本轮把 `AI` 也纳入规则目录白名单；`direct`、`reject`、`gfw` 作为全局根级控制文件保护。

## 归属与重复项

- Azure 规则统一归 `Microsoft/azure`，移除 `Cloud/azure` 及 `Microsoft/microsoft` 内的重复域名。
- Cloudflare 统一归 `Cloud/cloudflare`，移除 `Developer/cloudflare` 中的重复项。
- Apple Music 统一归 `Media/applemusic`，移除 `Apple/music` 重复项。
- Google Cloud 统一归 `Google/cloud`，移除 `Cloud/google` 重复项，并从 `Google/google` 移除已由专属列表覆盖的重复项目。
- `apple-cloudkit.com` 保留在 `Apple/developer`，从 `Apple/icloud` 删除重复项。
- Replit 的服务记录归到 AI 目录，`Developer/replit` 的重复项被移除。
- 7 条 Microsoft Copilot 域名从 `Microsoft/copilot` 转到 `AI/copilot`，目标为 `其他 AI`，并把其 provider 放到普通 Microsoft provider 前。
- 与 AI 服务重叠的 direct 条目按 AI 具体规则处理；未将 `reject`、`direct`、`gfw` 当成互斥业务分类，它们仍按配置的全局规则顺序生效。
- `discord-attachments-uploads-prd.storage.googleapis.com` 虽然位于 Google Storage 域名之下，但服务归属无法从现有规则证据确定；已移出 Google 业务文件并留在 `review/unresolved`，不自动赋予代理目标。

## 关键字与完整域名

- 41 个经配置的 `DOMAIN-KEYWORD` 规则以 `priority: 10` 输出；20 个经配置的必要完整域名以 `DOMAIN-SUFFIX` 输出，priority 为 20；12 条 Telegram CIDR 保持网络规则类型。
- `chatgpt`、`openai`、`searchgpt` 等 token 指向明确的 AI 目标。规则细节与理由以 [config.json](../tools/ruleset_manager/config.json) 为准。
- 本轮没有加入 `oai`、`codex`、`deepseek`、`cursor`、`replit`、`llama`、`comfy`、`sora` 作为全局 `DOMAIN-KEYWORD`：其中部分过宽，部分当前证据不足以支持 substring 规则。相关 AI 服务域名条目仍按其具体域名及 provider 配置保留。
- CIDR 输入独立识别为 `IP-CIDR` 或 `IP-CIDR6`，不进入关键字或域名后缀优化。

## 冲突与优先级

- 共配置 24 组需要检查的父子域覆盖。AI 子域规则必须排在普通父域后缀之前，例如 Gemini 端点在 `google.com` / `googleapis.com` 前，Copilot blob 端点在 `windows.net` 前。
- Profile 块顺序配置为：`reject` 0；AI 关键字 10；AI 具体后缀 20；AI provider 25；direct 与 Telegram 35；普通业务 provider 60；`gfw` 90；`MATCH` 100。数字越小越先匹配。
- 该顺序来自 `rule_precedence`、`ai_priority`、`ai_priority_rules`、`parent_child_conflicts`，由脚本按值执行和验证。

## review 与无法复核项

- 当前 `review_merge_map` 为空：工作区没有原始逐行 review 文件可供重新归类；未映射行按配置保留在 review，脚本没有默认目标。
- 旧报告称有 24,958 行 review 曾被处理，其中 19,419 行使用旧默认目标 `gfw`。对应源文件和引用的 worktree 备份均缺失，不能视为本轮复核，也不能由当前备份恢复。
- `applications`、`cncidr`、`lancidr`、`private`、`telegramcidr` 源文件当前都缺失。转换规则已经配置，但本轮不能对照原始输入执行或证明完整性。现有 `direct` 有 98 条 `PROCESS-NAME` 且没有 CIDR，`Media/telegram` 有 12 条裸 CIDR。
- 仓库内 profile 对重复文件的引用已更新；仓库外是否存在原始 raw URL 订阅者无法在当前工作区确认。
