# Ruleset Change Report

- Mode: **APPLY**
- Generated: `2026-12-07T11:10:12.293961+00:00`
- Tool: `ruleset_manager.py` 1.0.0
- Root: `/home/fonzo/Projects/ClashRulePro`
- Backup: `/home/fonzo/Projects/ClashRulePro/.ruleset-backup/20261207T111012293981Z`

## Summary

| Operation | Count |
|---|---:|
| assign-record | 8 |
| delete-empty | 9 |
| generate-rules | 1 |
| remove-duplicate | 167 |
| update-profile-order | 2 |

## File changes

| Path | Action | Before bytes | After bytes |
|---|---|---:|---:|
| `AI/copilot` | create | 0 | 211 |
| `AI/deepseek` | delete | 0 | 0 |
| `AI/runway` | delete | 0 | 0 |
| `AI/stability` | delete | 0 | 0 |
| `Apple/icloud` | write | 245 | 226 |
| `Apple/music` | delete | 176 | 0 |
| `Cloud/azure` | delete | 1501 | 0 |
| `Cloud/google` | delete | 101 | 0 |
| `Developer/cloudflare` | delete | 1092 | 0 |
| `Developer/replit` | delete | 11 | 0 |
| `Google/cloud` | write | 101 | 46 |
| `Google/google` | write | 5773 | 5706 |
| `Microsoft/copilot` | delete | 211 | 0 |
| `Microsoft/microsoft` | write | 5960 | 5865 |
| `build/generated-rules.txt` | write | 3565 | 2665 |
| `direct` | write | 3136231 | 3136184 |
| `profiles/ProRules-rules.yaml` | write | 14594295 | 14585862 |
| `profiles/ProRules.yaml` | write | 42022 | 39594 |
| `review/unresolved` | create | 0 | 55 |

## Semantic decision trail

- `remove-duplicate` `aadrm.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `aadrm.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure-api.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure-devices-int.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure-devices.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure-dns.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure-dns.info` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure-dns.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure-dns.org` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure-mobile.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure-sphere.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure-test.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure.microsoft.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azure.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurecomcdn.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurecomm.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurecontainer.io` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurecosmos.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurecosmosdb.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurecosmosdb.info` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurecosmosdb.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurecr.io` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azuredatabricks.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azuredevopslaunch.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azuredigitaltwin.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azuredigitaltwins.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azuredigitaltwins.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azuredns-prd.info` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azuredns-prd.org` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azureedge-test.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azureedge.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azureedge.us` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurefd.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azureiotcentral.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azureiotsolutions.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azureiotsuite.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azuremarketplace.microsoft.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azureplanetscale.info` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azureplanetscale.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azureserviceprofiler.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azuresmartspaces.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurestackvalidation.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurestaticapps.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `azurewebsites.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `bingsettingssearch.trafficmanager.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `botframework.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `botframework.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `client-teamviewer-com.trafficmanager.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `cloudapp.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `cosmosdb.info` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `cosmosdb.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `dc.applicationinsights.azure.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `devopsms.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `dotnetcli.trafficmanager.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `epc-de-agent-proxy.germanywestcentral.cloudapp.azure.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `gigabyte2.azureedge.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `gotcosmos.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `live.applicationinsights.azure.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `management-azure-devices-int.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `management-azure-devices.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `microsoftazuread-sso.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `microsoftazuresponsorships.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `microsofteca.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `microsofteca.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `microsoftiotcentral.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `microsoftiotcentral.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `playfab.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `playfab.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `playfabapi.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `playfabapi.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `serverlesslibrary.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `sundry-star-net-geo.trafficmanager.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `trafficmanager.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `tryfunctions.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `vscode-sync-insiders.trafficmanager.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `vscode-sync.trafficmanager.net` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `windowsazure.com` — Azure is Microsoft cloud; Microsoft/azure is the sole owner.
- `remove-duplicate` `argotunnel.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `browser.run` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cf-ipfs.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cfargotunnel.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cfdata.org` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cfl.re` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare-dns.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare-ech.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare-esni.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare-gateway.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare-ipfs.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare-quic.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare-terms-of-service-abuse.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare.app` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare.dev` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare.net` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare.pay` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflare.tv` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflareaccess.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflareapps.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflarebolt.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflarebrowser.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflarechallenge.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflareclient.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflarecp.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflareok.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflarepartners.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflareportal.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflarepreview.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflareregistrar.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflareresearch.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflareresolve.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflaressl.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflarestatus.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflarestorage.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflarestream.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflaresupport.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflaretest.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflarewarp.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `cloudflareworkers.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `encryptedsni.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `every1dns.net` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `foundationdns.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `foundationdns.net` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `foundationdns.org` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `imagedelivery.net` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `isbgpsafeyet.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `one.one.one` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `pacloudflare.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `pages.dev` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `r2.dev` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `teamviewer.com.cdn.cloudflare.net` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `time.cloudflare.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `trycloudflare.com` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `videodelivery.net` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `warp.plus` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `workers.dev` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `www.quora.com.cdn.cloudflare.net` — Cloudflare domains are one network/platform service inventory; keep the Cloud source as the single owner.
- `remove-duplicate` `applemusic.berlin` — Apple Music is a streaming service; keep the Media provider as its sole owner.
- `remove-duplicate` `applemusic.co` — Apple Music is a streaming service; keep the Media provider as its sole owner.
- `remove-duplicate` `applemusic.com` — Apple Music is a streaming service; keep the Media provider as its sole owner.
- `remove-duplicate` `applemusic.com.au` — Apple Music is a streaming service; keep the Media provider as its sole owner.
- `remove-duplicate` `applemusic.hamburg` — Apple Music is a streaming service; keep the Media provider as its sole owner.
- `remove-duplicate` `applemusic.wang` — Apple Music is a streaming service; keep the Media provider as its sole owner.
- `remove-duplicate` `applemusicconnect.com` — Apple Music is a streaming service; keep the Media provider as its sole owner.
- `remove-duplicate` `applemusicfestival.com` — Apple Music is a streaming service; keep the Media provider as its sole owner.
- `remove-duplicate` `musickit.net` — Apple Music is a streaming service; keep the Media provider as its sole owner.
- `remove-duplicate` `wwwapplemusic.com` — Apple Music is a streaming service; keep the Media provider as its sole owner.
- `remove-duplicate` `appspot.com` — Google Cloud endpoints belong to Google/cloud; remove the duplicate Cloud classification.
- `remove-duplicate` `appspot.com` — Google Cloud endpoints belong to Google/cloud; remove the duplicate Cloud classification.
- `remove-duplicate` `cloudfunctions.net` — Google Cloud endpoints belong to Google/cloud; remove the duplicate Cloud classification.
- `remove-duplicate` `gcr.io` — Google Cloud endpoints belong to Google/cloud; remove the duplicate Cloud classification.
- `remove-duplicate` `run.app` — Google Cloud endpoints belong to Google/cloud; remove the duplicate Cloud classification.
- `remove-duplicate` `discord-attachments-uploads-prd.storage.googleapis.com` — The hostname identifies a Discord attachment endpoint hosted under Google storage; the available list does not establish the intended Discord policy target, so exclude it from Google business sets and retain it for review.
- `remove-duplicate` `discord-attachments-uploads-prd.storage.googleapis.com` — The hostname identifies a Discord attachment endpoint hosted under Google storage; the available list does not establish the intended Discord policy target, so exclude it from Google business sets and retain it for review.
- `remove-duplicate` `discord-attachments-uploads-prd.storage.googleapis.com` — The hostname identifies a Discord attachment endpoint hosted under Google storage; the available list does not establish the intended Discord policy target, so exclude it from Google business sets and retain it for review.
- `assign-record` `discord-attachments-uploads-prd.storage.googleapis.com` — The hostname identifies a Discord attachment endpoint hosted under Google storage; the available list does not establish the intended Discord policy target, so exclude it from Google business sets and retain it for review.
- `remove-duplicate` `replit.com` — The shared replit.com host cannot distinguish IDE from AI features; the task explicitly gives AI precedence for Replit AI, so AI owns this domain.
- `remove-duplicate` `apple-cloudkit.com` — apple-cloudkit.com is a CloudKit developer API; Apple/developer is its single owner.
- `remove-duplicate` `copilot-proxy.githubusercontent.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `assign-record` `copilot-proxy.githubusercontent.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `remove-duplicate` `copilot-stg.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `assign-record` `copilot-stg.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `remove-duplicate` `copilot-workspace.githubnext.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `assign-record` `copilot-workspace.githubnext.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `remove-duplicate` `copilot.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `assign-record` `copilot.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `remove-duplicate` `copilotprodattachments.blob.core.windows.net` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `assign-record` `copilotprodattachments.blob.core.windows.net` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `remove-duplicate` `githubcopilot.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `assign-record` `githubcopilot.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `remove-duplicate` `production-copilot-host-westus.webpubsub.azure.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `assign-record` `production-copilot-host-westus.webpubsub.azure.com` — Microsoft Copilot endpoints are AI assistant services; AI owns them and the profile target is the AI policy group.
- `remove-duplicate` `kimi.ai` — The configured AI-first policy owns these AI service domains; remove their direct-route duplicates.
- `remove-duplicate` `minimax.io` — The configured AI-first policy owns these AI service domains; remove their direct-route duplicates.
- `generate-rules` `build/generated-rules.txt` — 
- `delete-empty` `AI/deepseek` — 
- `delete-empty` `AI/runway` — 
- `delete-empty` `AI/stability` — 
- `delete-empty` `Apple/music` — 
- `delete-empty` `Cloud/azure` — 
- `delete-empty` `Cloud/google` — 
- `delete-empty` `Developer/cloudflare` — 
- `delete-empty` `Developer/replit` — 
- `delete-empty` `Microsoft/copilot` — 
- `update-profile-order` `profiles/ProRules.yaml` — Apply explicit provider removals, AI provider move, and configured keyword rules from config.json.
- `update-profile-order` `profiles/ProRules-rules.yaml` — Apply explicit provider removals, AI provider move, and configured keyword rules from config.json.
