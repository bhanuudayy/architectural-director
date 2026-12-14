# Research and capability decisions

Checked 2026-12-14. No pre-existing repo, media, Blender scene, direction file or
friend's authenticated connector was supplied. The sole supplied asset was the
implementation brief. Source clones used for inspection are outside this repository;
no upstream content was copied. All links below were opened; Git repositories were
cloned and the listed source files inspected at these exact commits.

| Lead and verified source | Commit / license | Inspected interface and decision |
|---|---|---|
| [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) | `8bfd2ac12e45395054c55b09f5f5df0bedba8f66`; current GPL-3.0-or-later (legacy MIT through 2.3.4 separately noted upstream) | `src/blender_mcp/server.py`, `safe_mode.py`, both license files. Offers scene info, viewport and code execution. Safe mode permits mutations/render/save, so it is not a read-only guarantee. No dependency/code reuse; runtime must verify observational operations or use existing images. |
| [Visual storytelling skills](https://github.com/leynos/visual-storytelling-skills) | `5ee28c8933a40374230ab05ba9b77c7f428d1255`; ISC | `skills/video-generator/SKILL.md`, its MCP research reference and file layout. Skill prose and media tooling exist; routing assumptions do not establish current Cowork/account capability. No reuse. |
| [Higgsfield skills](https://github.com/higgsfield-ai/skills) | `27000402070db19d958789d05b3b52b6f4718d7c`; MIT | `.claude-plugin/plugin.json`, generation Skill and model catalog. CLI-centered generation, model routing and plugin packaging; automatic model defaults and blocking calls conflict with this locked handoff/policy. No reuse or installation. |
| [Seedance prompt skill](https://github.com/jutsuhq/higgsfield-seedance-prompt-skill) | `4db0f38101ee48e89ecc5dde1f4cdef3cba39707`; MIT | `SKILL.md`, `scripts/analyze-video.sh`, license. Prompt/FFmpeg helpers; no durable queue or approval engine. Original implementation rather than importing shell scripts. |
| [Floor-plan walkthrough](https://www.novitckii.com/resources/floor-plan-walkthrough/) | web guide, dated November 30, 2026; no reuse license established | Describes creating a house/camera path and new renders. Those actions exceed this release. Inspiration only; no prose or prompt reuse. |

## Official evidence

- [Cowork getting started](https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork): current documentation describes account-hosted sessions and Windows availability. It does not prove access to this laptop's folders or open Blender. Explicit round-trip handoff remains mandatory; no promised background host execution.
- [Cowork plugin help](https://support.claude.com/en/articles/13837440-use-plugins-in-claude): custom upload and plugin Skill discovery are documented; it directs authors to the Code plugin reference. Upload into the friend's Cowork host is unverified here.
- [Plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference): `.claude-plugin/plugin.json`, skill directory paths and root agents/ layout. We use a minimal manifest and canonical `./skill/` directory. No hooks, bin/, MCP server or unverified connector config. Local structural validation plus installed official CLI validation are recorded in acceptance.md.
- [Custom Skill packaging](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills): metadata plus a single named root folder in ZIP and relative resources. The generated fallback includes that structure and the dependency-free engine.
- [Subagent reference](https://code.claude.com/docs/en/sub-agents): native Markdown agent definitions are a supported Code interface. This is not evidence of Cowork-native concurrent delegation or connector propagation. Those remain runtime checks; sequential role execution is the supported fallback.
- [Computer use reference](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool): screenshot/input capabilities exist in an API environment; no implication that Cowork sees the host Blender process. No API integration is added.
- [Higgsfield integration setup](https://higgsfield.ai/enterprise-help-center/platform/integrations): official OAuth MCP setup and workspace checks. It warns that transport errors need reconciliation before another submission. No live account or tool listing was accessed.
- [Higgsfield MCP billing](https://higgsfield.ai/creator-hub/help-center/integrations/what-is-higgsfield-mcp): MCP consumes credits; web unlimited entitlement does not transfer. Therefore every generation is blocked pending explicit operator authorization, verified workspace and cap. Billing ambiguity always fails closed.
- [Seedance model help](https://higgsfield.ai/creator-hub/help-center/ai-models/how-do-i-use-seedance) and [November changelog](https://higgsfield.ai/creator-hub/changelog/2026-11): Seedance 2.5 is documented, but settings differ across pages. Neither proves MCP/account support. No durations, resolutions, reference counts, model/tool IDs or prices are embedded as provider defaults.
- [API reference](https://open.higgsfield.ai/models/bytedance/seedance-2.5/text-to-video/api-reference): developer API exists, distinct from the authorized MCP. Excluded from implementation.
- The older custom connector help URL `https://support.claude.com/en/articles/11503834-building-custom-connectors-via-remote-mcp-servers` could not be fetched; no claims depend on it. Use the accessible official Higgsfield instructions above.

## Capability matrix

| Capability | Verified here | Runtime action |
|---|---|---|
| Python/FFmpeg local processing, journal/gates | offline tested; see acceptance | doctor in host or explicit manual handoff |
| Plugin/Skill archives and manifest | files, integrity, local discovery and official CLI checks | upload/enable and inspect `/` on target Cowork |
| Native agent concurrency/tool restriction | not observed | head-directed sequential roles unless verified |
| Blender scene/viewport access | none | existing evidence or proven read-only authorized capability |
| Seedance 2.5 MCP model, upload modes/limits/settings | unverified account contract | discover actual tools/schema and record capabilities JSON |
| Job IDs, async poll, cancel, retrieval, Retry-After | mock fixture only | use only exposed operations; never assume idempotency |
| Unlimited MCP generation | not supported by current billing docs | explicit scoped credit approval mandatory |
| Windows onboarding and HP Victus hardware | Windows CI installer/tests passed; target laptop untested | follow target-host checklist; see acceptance.md |

MIT was selected for original code to support fork/ZIP reuse and keep installation
small. External tools retain their own licenses; no Blender or upstream skill code is
bundled. Current documentation does not establish live compatibility or footage quality.
