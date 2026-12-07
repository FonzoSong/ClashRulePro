# Ruleset Processing Change Report

> **Mode: APPLY** - the changes below were executed.

- Generated: `2026-12-07T05:15:03Z`
- Tool: `ruleset_processor` v1.0.0
- Config: `/home/fonzo/Projects/ClashRulePro/.agents/worktrees/dsh-5913b6b4-e8da/tools/ruleset_processor/config.yaml`
- Ruleset root: `/home/fonzo/Projects/ClashRulePro/.agents/worktrees/dsh-5913b6b4-e8da`
- Backup: `/home/fonzo/Projects/ClashRulePro/.agents/worktrees/dsh-5913b6b4-e8da/.ruleset-backup/20261207T051459391109Z/manifest.json`

## 1. Summary

| Stage | Count | Notes |
|---|---|---|
| Empty files | 31 | 0-byte files in configured scope |
| Review merge | 24958 | 24958 lines read, 4011 duplicates skipped |
| Generated rules | 83 | priority-ordered DOMAIN-KEYWORD / DOMAIN-SUFFIX / CIDR |
| Integrations | 5667 | lines appended to direct / Media/telegram |
| Whitelist cleanup | 0 | paths outside the configured whitelist |
| Warnings | 6 | see section 8 |

## 2. Empty-file cleanup

| File | Size | Action |
|---|---|---|
| Apple/appstore | 0 B | delete |
| Apple/intelligence | 0 B | delete |
| Apple/testflight | 0 B | delete |
| Cloud/linode | 0 B | delete |
| Cloud/ovh | 0 B | delete |
| Developer/codepen | 0 B | delete |
| Developer/codesandbox | 0 B | delete |
| Developer/gitpod | 0 B | delete |
| Developer/linear | 0 B | delete |
| Developer/neon | 0 B | delete |
| Developer/planetscale | 0 B | delete |
| Developer/railway | 0 B | delete |
| Developer/render | 0 B | delete |
| Developer/sonarqube | 0 B | delete |
| Developer/stackblitz | 0 B | delete |
| Developer/supabase | 0 B | delete |
| Developer/swagger | 0 B | delete |
| Media/youtubemusic | 0 B | delete |
| Payment/2checkout | 0 B | delete |
| Payment/adyen | 0 B | delete |
| Payment/airwallex | 0 B | delete |
| Payment/lemonsqueezy | 0 B | delete |
| Payment/neteller | 0 B | delete |
| Payment/paddle | 0 B | delete |
| Payment/paybit | 0 B | delete |
| Payment/payoneer | 0 B | delete |
| Payment/revolut | 0 B | delete |
| Payment/skrill | 0 B | delete |
| Repository/gradle | 0 B | delete |
| Repository/maven | 0 B | delete |
| review/invalid | 0 B | delete |

## 3. Review merge

| Source | Lines | Target | Added | Dup | Via default |
|---|---|---|---|---|---|
| review/ambiguous | 300 | Apple/icloud | 0 | 1 | 0 |
| review/ambiguous | 300 | Apple/music | 0 | 1 | 0 |
| review/ambiguous | 300 | Cloud/cloudflare | 0 | 58 | 0 |
| review/ambiguous | 300 | Cloud/google | 0 | 3 | 0 |
| review/ambiguous | 300 | Developer/replit | 0 | 1 | 0 |
| review/ambiguous | 300 | Google/google | 2 | 0 | 0 |
| review/ambiguous | 300 | Media/applemusic | 0 | 9 | 0 |
| review/ambiguous | 300 | Microsoft/azure | 0 | 61 | 0 |
| review/ambiguous | 300 | Microsoft/microsoft | 6 | 0 | 0 |
| review/ambiguous | 300 | Microsoft/nuget | 0 | 2 | 0 |
| review/ambiguous | 300 | Payment/paypal | 113 | 0 | 0 |
| review/ambiguous | 300 | Repository/huggingface | 0 | 3 | 0 |
| review/ambiguous | 300 | gfw | 13 | 0 | 13 |
| review/ambiguous | 300 | reject | 27 | 0 | 0 |
| review/unknown | 24658 | Apple/apple | 223 | 0 | 0 |
| review/unknown | 24658 | Cloud/cloudflare | 1 | 0 | 0 |
| review/unknown | 24658 | Google/google | 25 | 0 | 0 |
| review/unknown | 24658 | Microsoft/microsoft | 2 | 0 | 0 |
| review/unknown | 24658 | gfw | 19406 | 3862 | 19406 |
| review/unknown | 24658 | reject | 1129 | 10 | 0 |

Source files removed after merge: `review/ambiguous`, `review/unknown`

## 4. AI rule extraction & generated rules

- AI priority block enabled: `True`
- Source directory: `AI` (108 domains)
- Source directory retained by whitelist: `True`
- Rules generated: 83 (keyword 49, suffix 22, CIDR 12)
- Keywords not found in source (still emitted as configured): `codex`, `deepseek`

### Emitted rule order (first 100 rules)

```text
DOMAIN-KEYWORD,chatgpt,OpenAI
DOMAIN-KEYWORD,openai,OpenAI
DOMAIN-KEYWORD,oai,OpenAI
DOMAIN-KEYWORD,searchgpt,OpenAI
DOMAIN-KEYWORD,sora,OpenAI
DOMAIN-KEYWORD,codex,OpenAI
DOMAIN-KEYWORD,gemini,Gemini
DOMAIN-KEYWORD,deepmind,Gemini
DOMAIN-KEYWORD,notebooklm,Gemini
DOMAIN-KEYWORD,gemma,Gemini
DOMAIN-KEYWORD,antigravity,Gemini
DOMAIN-KEYWORD,cloudcode,Gemini
DOMAIN-KEYWORD,cloudaicompanion,Gemini
DOMAIN-KEYWORD,appsgenaiserver,Gemini
DOMAIN-KEYWORD,claude,Anthropic
DOMAIN-KEYWORD,anthropic,Anthropic
DOMAIN-KEYWORD,deepseek,DeepSeek
DOMAIN-KEYWORD,groq,Groq
DOMAIN-KEYWORD,mistral,Mistral AI
DOMAIN-KEYWORD,perplexity,Perplexity
DOMAIN-KEYWORD,pplx,Perplexity
DOMAIN-KEYWORD,ppl-ai,Perplexity
DOMAIN-KEYWORD,grok,其他 AI
DOMAIN-KEYWORD,cohere,其他 AI
DOMAIN-KEYWORD,elevenlabs,其他 AI
DOMAIN-KEYWORD,midjourney,其他 AI
DOMAIN-KEYWORD,huggingface,其他 AI
DOMAIN-KEYWORD,cursor,其他 AI
DOMAIN-KEYWORD,windsurf,其他 AI
DOMAIN-KEYWORD,codeium,其他 AI
DOMAIN-KEYWORD,replit,其他 AI
DOMAIN-KEYWORD,ollama,其他 AI
DOMAIN-KEYWORD,openrouter,其他 AI
DOMAIN-KEYWORD,langchain,其他 AI
DOMAIN-KEYWORD,llama,其他 AI
DOMAIN-KEYWORD,civitai,其他 AI
DOMAIN-KEYWORD,cerebras,其他 AI
DOMAIN-KEYWORD,kimi,其他 AI
DOMAIN-KEYWORD,minimax,其他 AI
DOMAIN-KEYWORD,manus,其他 AI
DOMAIN-KEYWORD,lovart,其他 AI
DOMAIN-KEYWORD,openart,其他 AI
DOMAIN-KEYWORD,tripo3d,其他 AI
DOMAIN-KEYWORD,notegpt,其他 AI
DOMAIN-KEYWORD,nousresearch,其他 AI
DOMAIN-KEYWORD,deepwiki,其他 AI
DOMAIN-KEYWORD,jasper,其他 AI
DOMAIN-KEYWORD,comfy,其他 AI
DOMAIN-KEYWORD,lmstudio,其他 AI
DOMAIN-SUFFIX,chat.com,OpenAI
DOMAIN-SUFFIX,chatgpt.com,OpenAI
DOMAIN-SUFFIX,gemini.google.com,Gemini
DOMAIN-SUFFIX,ai.studio,Gemini
DOMAIN-SUFFIX,ai.google.dev,Gemini
DOMAIN-SUFFIX,google.ai,Gemini
DOMAIN-SUFFIX,crixet.com,OpenAI
DOMAIN-SUFFIX,character.ai,其他 AI
DOMAIN-SUFFIX,x.ai,其他 AI
DOMAIN-SUFFIX,h2o.ai,其他 AI
DOMAIN-SUFFIX,meta.ai,其他 AI
DOMAIN-SUFFIX,metaaiusercontent.com,其他 AI
DOMAIN-SUFFIX,poe.com,其他 AI
DOMAIN-SUFFIX,poecdn.net,其他 AI
DOMAIN-SUFFIX,sider.ai,其他 AI
DOMAIN-SUFFIX,gamma.app,其他 AI
DOMAIN-SUFFIX,devin.ai,其他 AI
DOMAIN-SUFFIX,hf.co,其他 AI
DOMAIN-SUFFIX,hf.space,其他 AI
DOMAIN-SUFFIX,google.com,Google
DOMAIN-SUFFIX,apple.com,Apple
DOMAIN-SUFFIX,microsoft.com,Microsoft
IP-CIDR,91.105.192.0/23,社交通信,no-resolve
IP-CIDR,91.108.4.0/22,社交通信,no-resolve
IP-CIDR,91.108.8.0/21,社交通信,no-resolve
IP-CIDR,91.108.16.0/21,社交通信,no-resolve
IP-CIDR,91.108.56.0/22,社交通信,no-resolve
IP-CIDR,95.161.64.0/20,社交通信,no-resolve
IP-CIDR,149.154.160.0/20,社交通信,no-resolve
IP-CIDR,185.76.151.0/24,社交通信,no-resolve
IP-CIDR6,2001:67c:4e8::/48,社交通信,no-resolve
IP-CIDR6,2001:b28:f23c::/47,社交通信,no-resolve
IP-CIDR6,2001:b28:f23f::/48,社交通信,no-resolve
IP-CIDR6,2a0a:f280::/32,社交通信,no-resolve
```

- Precedence check: keyword max priority `10` vs suffix min priority `20` -> **PASS** (keyword rules emitted first: `True`)

## 5. Integrations

| Label | Source | Target | Lines | Added | Dup | CIDR | Domain | Other |
|---|---|---|---|---|---|---|---|---|
| direct_integration | applications | direct | 98 | 98 | 0 | 0 | 0 | 98 |
| direct_integration | cncidr | direct | 5402 | 5402 | 0 | 5402 | 0 | 0 |
| direct_integration | lancidr | direct | 28 | 28 | 0 | 28 | 0 | 0 |
| direct_integration | private | direct | 132 | 127 | 5 | 0 | 132 | 0 |
| media_telegram | telegramcidr | Media/telegram | 12 | 12 | 0 | 12 | 0 | 0 |

## 6. Whitelist cleanup

_No entries outside the whitelist._

## 7. Backup & rollback

- Backup directory: `/home/fonzo/Projects/ClashRulePro/.agents/worktrees/dsh-5913b6b4-e8da/.ruleset-backup/20261207T051459391109Z`
- Manifest: `/home/fonzo/Projects/ClashRulePro/.agents/worktrees/dsh-5913b6b4-e8da/.ruleset-backup/20261207T051459391109Z/manifest.json`
- Rollback: `python tools/ruleset_processor/process_ruleset.py --restore /home/fonzo/Projects/ClashRulePro/.agents/worktrees/dsh-5913b6b4-e8da/.ruleset-backup/20261207T051459391109Z`

## 8. Warnings & manual follow-up

- AI/ is retained (cleanup.whitelist.whitelist_dirs) because its records are the highest-priority domain rules. Keep the ai_* rule-providers and place them at the very top of prepend-rules, before generic category providers, so AI keyword/suffix rules win conflicts.
- direct now contains CIDR and PROCESS-NAME lines merged from cncidr, lancidr, private and applications. The direct rule-provider behaviour in ProRules.yaml is 'domain'; switch it to 'classical' (or split the lists) before publishing.
- gfw is retained as a protected legacy catch-all (cleanup.whitelist.keep_paths) although it is outside the configured directory whitelist. Confirm whether it should be removed in a follow-up run.
- build/generated-rules.txt is priority-ordered but is not wired into ProRules.yaml yet; merge it at the top of prepend-rules to enforce the AI DOMAIN-KEYWORD precedence over generic DOMAIN-SUFFIX rule-sets.
- 19419 review lines were mapped via 'default_target'; review the rules/defaults in config.yaml if that was not intended.
- AI keywords configured but not present in the AI source dir (still emitted as configured): codex, deepseek
