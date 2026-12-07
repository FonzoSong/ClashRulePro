# AI priority review

Status: **PASS**

The rule sequence is read from the generated profile. The processor does not infer service precedence.

Configured precedence:
- priority 0: reject — Global denylist is first by configured profile policy.
- priority 10: AI keyword rules — Configured AI keywords precede all category rule sets.
- priority 20: AI service suffixes and providers — AI-specific domains precede generic service parents and ordinary categories.
- priority 35: direct and Telegram controls — Global direct and Telegram rules follow AI-specific rules.
- priority 60: ordinary category providers — Ordinary business providers follow AI.
- priority 90: gfw — Legacy catch-all is last among providers.

## Checks

- **PASS** AI providers precede ordinary providers: `{"ai_last": 58, "ordinary_first": 61}`
- **PASS** Configured provider references exist: `{"missing": []}`
- **PASS** AI keywords precede AI providers: `{"keyword_last": 41, "ai_first_provider": 42}`
- **PASS** ai.google.dev before google.dev: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210395, "parent_line": 327417}`
- **PASS** alkalicore-pa.clients6.google.com before google.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210397, "parent_line": 327868}`
- **PASS** alkalimakersuite-pa.clients6.google.com before google.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210398, "parent_line": 327868}`
- **PASS** antigravity-pa.googleapis.com before googleapis.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210399, "parent_line": 327568}`
- **PASS** antigravity.googleapis.com before googleapis.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210400, "parent_line": 327568}`
- **PASS** appsgenaiserver-pa.clients.google.com before google.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210401, "parent_line": 327868}`
- **PASS** appsgenaiserver-pa.clients6.google.com before google.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210402, "parent_line": 327868}`
- **PASS** appsgenaiserver-pa.googleapis.com before googleapis.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210403, "parent_line": 327568}`
- **PASS** cloudaicompanion.googleapis.com before googleapis.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210404, "parent_line": 327568}`
- **PASS** cloudcode-pa.googleapis.com before googleapis.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210405, "parent_line": 327568}`
- **PASS** copilotprodattachments.blob.core.windows.net before windows.net: `{"child_target": "其他 AI", "parent_target": "Microsoft", "child_line": 210456, "parent_line": 326854}`
- **PASS** daily-cloudcode-pa.googleapis.com before googleapis.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210406, "parent_line": 327568}`
- **PASS** geminiweb-pa.clients.google.com before google.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210408, "parent_line": 327868}`
- **PASS** geminiweb-pa.clients6.google.com before google.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210409, "parent_line": 327868}`
- **PASS** notebooklm-pa.googleapis.com before googleapis.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210412, "parent_line": 327568}`
- **PASS** notebooklm.googleapis.com before googleapis.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210413, "parent_line": 327568}`
- **PASS** openaiapi-site.azureedge.net before azureedge.net: `{"child_target": "OpenAI", "parent_target": "Microsoft", "child_line": 210431, "parent_line": 326493}`
- **PASS** openaiassets.blob.core.windows.net before windows.net: `{"child_target": "OpenAI", "parent_target": "Microsoft", "child_line": 210432, "parent_line": 326854}`
- **PASS** openaicom-api-bdcpf8c6d2e9atf6.z01.azurefd.net before azurefd.net: `{"child_target": "OpenAI", "parent_target": "Microsoft", "child_line": 210433, "parent_line": 326495}`
- **PASS** openaicomproductionae4b.blob.core.windows.net before windows.net: `{"child_target": "OpenAI", "parent_target": "Microsoft", "child_line": 210435, "parent_line": 326854}`
- **PASS** ppl-ai-file-upload.s3.amazonaws.com before amazonaws.com: `{"child_target": "Perplexity", "parent_target": "开发与下载", "child_line": 210442, "parent_line": 328712}`
- **PASS** production-copilot-host-westus.webpubsub.azure.com before azure.com: `{"child_target": "其他 AI", "parent_target": "Microsoft", "child_line": 210458, "parent_line": 326474}`
- **PASS** production-openaicom-storage.azureedge.net before azureedge.net: `{"child_target": "OpenAI", "parent_target": "Microsoft", "child_line": 210437, "parent_line": 326493}`
- **PASS** webchannel-alkalimakersuite-pa.clients6.google.com before google.com: `{"child_target": "Gemini", "parent_target": "Google", "child_line": 210414, "parent_line": 327868}`

## Parent and child rule conflicts

- `ai.google.dev` is covered by `google.dev`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `alkalicore-pa.clients6.google.com` is covered by `google.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `alkalimakersuite-pa.clients6.google.com` is covered by `google.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `antigravity-pa.googleapis.com` is covered by `googleapis.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `antigravity.googleapis.com` is covered by `googleapis.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `appsgenaiserver-pa.clients.google.com` is covered by `google.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `appsgenaiserver-pa.clients6.google.com` is covered by `google.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `appsgenaiserver-pa.googleapis.com` is covered by `googleapis.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `cloudaicompanion.googleapis.com` is covered by `googleapis.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `cloudcode-pa.googleapis.com` is covered by `googleapis.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `copilotprodattachments.blob.core.windows.net` is covered by `windows.net`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `daily-cloudcode-pa.googleapis.com` is covered by `googleapis.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `geminiweb-pa.clients.google.com` is covered by `google.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `geminiweb-pa.clients6.google.com` is covered by `google.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `notebooklm-pa.googleapis.com` is covered by `googleapis.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `notebooklm.googleapis.com` is covered by `googleapis.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `openaiapi-site.azureedge.net` is covered by `azureedge.net`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `openaiassets.blob.core.windows.net` is covered by `windows.net`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `openaicom-api-bdcpf8c6d2e9atf6.z01.azurefd.net` is covered by `azurefd.net`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `openaicomproductionae4b.blob.core.windows.net` is covered by `windows.net`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `ppl-ai-file-upload.s3.amazonaws.com` is covered by `amazonaws.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `production-copilot-host-westus.webpubsub.azure.com` is covered by `azure.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `production-openaicom-storage.azureedge.net` is covered by `azureedge.net`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
- `webchannel-alkalimakersuite-pa.clients6.google.com` is covered by `google.com`; The configured profile places AI-specific keyword rules and AI source rules before this generic parent suffix; the explicit child must remain earlier in the rendered rule sequence.
