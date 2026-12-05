<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/masthead-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/masthead-light.svg">
  <img alt="Nanda Leo Ardana - Control Plane and Systems Engineering" src="./assets/masthead-dark.svg" width="100%">
</picture>

<p align="center"><samp>b.s. computer science (uin jakarta) &middot; aws certified &middot; <a href="https://registry.modelcontextprotocol.io/?q=dev-shiki">mcp registry</a> &middot; <a href="https://glama.ai/mcp/servers/dev-shiki/gh-repro">glama</a> &middot; <a href="https://www.linkedin.com/in/nanda-leo-ardana-b91597220">linkedin</a> &middot; <a href="mailto:nandaleoardana@gmail.com">nandaleoardana@gmail.com</a></samp></p>

<p align="center">
  <a href="https://github.com/dev-shiki/gh-repro"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/card-flagship-dark.svg"><source media="(prefers-color-scheme: light)" srcset="./assets/card-flagship-light.svg"><img alt="Flagship Artifact Bus: gh-repro" src="./assets/card-flagship-dark.svg" width="412"></picture></a>&nbsp;<a href="https://registry.modelcontextprotocol.io/?q=dev-shiki"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/card-mcp-dark.svg"><source media="(prefers-color-scheme: light)" srcset="./assets/card-mcp-light.svg"><img alt="Official MCP Registry Fleet" src="./assets/card-mcp-dark.svg" width="412"></picture></a>
</p>
<p align="center">
  <a href="https://github.com/search?q=author%3Adev-shiki+-user%3Adev-shiki+is%3Apublic+type%3Apr&type=pullrequests"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/card-upstream-dark.svg"><source media="(prefers-color-scheme: light)" srcset="./assets/card-upstream-light.svg"><img alt="Upstream Compiler and Protocol Patches" src="./assets/card-upstream-dark.svg" width="412"></picture></a>&nbsp;<a href="https://github.com/dev-shiki?tab=repositories&type=source"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/card-telemetry-dark.svg"><source media="(prefers-color-scheme: light)" srcset="./assets/card-telemetry-light.svg"><img alt="Infrastructure and Code Telemetry" src="./assets/card-telemetry-dark.svg" width="412"></picture></a>
</p>

<table>
<tr>
<td valign="top" width="50%">

#### Selected systems

- [gh-repro](https://github.com/dev-shiki/gh-repro) - Go `gh` CLI extension and stdio MCP server (`io.github.dev-shiki/gh-repro`) that turns failing GitHub Actions logs into one-line local test and lint reproducers without Docker. Ships 12 cross-platform binaries and a `ghcr.io` container image.
- [devops-portfolio-platform](https://github.com/dev-shiki/devops-portfolio-platform) - Go services on Kubernetes managed through ArgoCD GitOps, wired with Prometheus, Grafana, Loki, and Jaeger distributed tracing.
- [solana-capital-guard-mcp](https://github.com/dev-shiki/solana-capital-guard-mcp) - TypeScript MCP server that audits SPL Token-2022 mint extensions (permanent delegates, transfer hooks, freeze authorities) prior to vault execution.
- [manifest-lab](https://github.com/dev-shiki/manifest-lab) & [cortensor-release-gate](https://github.com/dev-shiki/cortensor-release-gate) - Conformance verifier and browser runtime for agentic web manifests, paired with a Python static security and pre-release QA runner.

</td>
<td valign="top" width="50%">

#### Upstream & architecture

- Ownership and consume-tracking checks in the Rust typechecker for [limitlessprojects/Go-Hybrid#4496](https://github.com/limitlessprojects/Go-Hybrid/pull/4496) and [#4490](https://github.com/limitlessprojects/Go-Hybrid/pull/4490), plus `str`/`bool`/`list` C99 codegen fixes in [bad-antics/lateralus-lang#64](https://github.com/bad-antics/lateralus-lang/pull/64).
- Go connector config validation and `--config` flag handling in [datazip-inc/olake-go#1458](https://github.com/datazip-inc/olake-go/pull/1458) and [#1442](https://github.com/datazip-inc/olake-go/pull/1442), alongside `MsgRun.MaxSend` session spend pre-checks in [gnoverse/gno-mcp#122](https://github.com/gnoverse/gno-mcp/pull/122).
- Six streamable-HTTP servers in the official MCP Registry under `io.github.dev-shiki/*` covering outbound domain preflight, package risk scoring, agent guardrails, changelog diffs, and archive inspection ([apify-mcp-suite](https://github.com/dev-shiki/apify-mcp-suite)).
- Source-level bug traces across `supabase/supabase`, `microsoft/pylance-release`, `apache/caldera`, `NVIDIA/gpu-operator`, and `paperclipai/paperclip`.

</td>
</tr>
</table>

<p align="right"><sub><samp>telemetry compiled from live github &amp; mcp registry endpoints via <a href="./scripts/render_profile.py">scripts/render_profile.py</a></samp></sub></p>
