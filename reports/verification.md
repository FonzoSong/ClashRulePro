# Verification Report

Status: **PASS (WITH 6 WARNINGS)**

All configured checks passed.

## Unresolved warnings

- **legacy-review-source** — 24,958 historical review rows are reported as consumed, including 19,419 rows mapped to gfw by an old default. Retain this provenance note; re-run semantic review if the original review files or backup are restored.
- **discord-upload-host** — discord-attachments-uploads-prd.storage.googleapis.com Move to review/unresolved and do not include it in active Google business sets.
- **keyword-scope** — The curated keyword list excludes unsupported codex/deepseek and broad oai/llama/comfy tokens; brand candidates remain subject to later false-positive review. Use the config reasons and priority; add a token only with domain evidence and a target decision.
- **global-list-overlap** — direct, reject, and gfw are global control lists outside business-category exclusivity. Preserve the configured order and review future overlaps as enforcement overrides.
- **external-raw-url-consumers** — Several duplicate-only files and empty AI placeholders are scheduled for deletion after their in-repo provider references are removed. Review consumers before publishing this path-changing refactor; backups preserve all removed files.
- **integration-source-files-missing** — applications, cncidr, lancidr, private, and telegramcidr are absent from the current workspace. Restore the five source files, review a dry-run plan, then apply and verify source-to-target completeness.
