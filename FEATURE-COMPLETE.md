# v1.0 / feature-complete acceptance contract

The product scope is a stable, native Winc Scala Metals integration, not a new
Scala IDE or an implementation of the VS Code extension.

**功能收敛目标（中文）**：内置 Metals 独立启动器、原生 Winc LSP、
JDK 自动识别/手选、服务端常用设置及 JVM 参数、sbt/SpinalHDL 真实语义、
手动启停和明确资源限制、稳定版与官方市场校验。以上主体已完成；
Windows 实机 Winc GUI 的一次验收仍是发布 v1.0 的主要用户侧门槛。
Linux 共享 daemon 关停边界已说明，不承诺未经验证的独占/自动关停；
若用户报告可复现问题再进入维护。停止新增功能，不再微调 GC、重复造 LSP、
复刻 VS Code 专属客户端或追 nightly。官方市场 PR 另行授权，不把本地
校验通过当作正式上架。 Once these criteria
are satisfied, feature expansion stops. Maintenance is bug fixes, stable Winc
and Metals compatibility, reproducible releases and dependency/security updates.

| Criterion | Current status / evidence |
| --- | --- |
| Winc 0.4.0 stable Scala LSP registration and standalone bundled Metals launcher, no Electron/WebView or extra GUI runtime | v0.4.0 release, real Winc CLI check/pack and actual packed native LSP on four architectures |
| Automatically discover a suitable native JDK; explicit Metals JDK and separate project JDK selection, actionable invalid configuration errors | Implemented, Go unit tests and native discovery/preflight in CI; Windows ARM64 excludes incorrect PE architecture |
| Expose actual common Metals server settings and JVM heap/options, distinguish VS Code-only features | 46 native settings; JSON typed merge and live override checks; effective JVM heap/GC verified in previous Windows runs |
| Real sbt/Scala 2.12/SpinalHDL LSP support, not fallback-only | Actual BSP import/compile and hover, cross-file definition, dependency definition, completion, inlay hints, diagnostics 6/6; standalone sbt runMain42; see v0.4.0 release |
| User-controlled LSP startup and shutdown without careless process termination | Standard LSP lifecycle verified; shared Bloop daemon behavior documented from official source; Windows x64 complete shared-client experiment passed with daemon restart/reconnect observed; Linux preserved/reused daemon, independent project connection/compile evidenced, later Linux shared-close/explicit-stop unverified; one re-open semantic timeout documented ([lifecycle note](BLOOP-LIFECYCLE.md)) |
| Architecture and portability | Windows/Linux x64 and Linux ARM64 Bloop verified; Windows ARM64 direct/local sbt only, explicit preflight, no native Bloop promise; x64 combined offline installer preserved |
| Release/registry preparation | Every published artifact redownloaded, SHA verified; reproducible pinned Actions/Go, 161 original JAR hashes, third-party source/notice supplement; official four-architecture manifest validator passes. Actual marketplace submission/review is separate, not claimed |
| Real Windows Winc GUI acceptance | **Remaining user-facing acceptance**: install v0.4.0 on actual user's Winc stable, verify settings/discovery, import a representative sbt project, semantic hover/definition/completion/diagnostics and Start/Stop Language Server. Cloud/CI CLI and LSP are real but not Winc GUI. Fix only confirmed blockers before a v1.0 tag |

## Stop conditions

- Do not add general new Scala editing features; Metals already implements the
  language service. No attempt to recreate VS Code-specific Test Explorer,
  Doctor, virtual JAR navigation UI or client-specific extensions.
- No more arbitrary heap/GC optimization rounds. Prior measured profiles and
  tradeoffs are documented; changes only in response to a real memory fault.
- No nightly Winc dependency, no unsafe network BSP workaround, no process
  killing unrelated Java or shared Bloop sessions.
- Native Windows ARM64 conditional direct sbt support is sufficient and honest;
  wait for upstream Bloop native DLL compatibility instead of modifying its
  original third-party material.
- Marketplace PR is optional and requires its own authorized review. A local
  official validator pass is not marketplace approval. GitHub release usability
  does not depend on listing.
- Once actual GUI acceptance and any confirmed lifecycle blocker are resolved,
  issue the stable v1.0 GitHub release if needed; otherwise keep the current
  verified release and stop development until a concrete bug or stable upstream
  compatibility update warrants maintenance.
