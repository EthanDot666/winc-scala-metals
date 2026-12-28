# Development roadmap

## Round 1 (announced via Feishu 2026-12-28 20:07–20:08 UTC+08)
- Register Metals 1.6.9 in Winc 0.4.0; adapt prior native launcher and preserve 161 pinned Maven JARs.
- Auto-detect JDK 17+ and provide location selection, independent project JDK, heap and server options.
- Map 46 settings where host and server support them; document differences from VS Code.
- Build Windows and Linux x64. Verify Winc CLI check/pack, real LSP startup/config/shutdown, dependency hashes.

## Proposed round 2 — not yet started
- Test a real synthetic sbt Scala 2.12 project build import and completion, hover, external dependency definition, diagnostic/inlay hints; assess native BSP vs Bloop memory. Verify the exact Winc stable settings restart paths, prevent stale configuration and optimize startup.
- Announce specific next-round goals to Ethan through the parent Dot in Feishu before work starts, and continue autonomously after that acknowledgment.

### Round 1 verification (2026-12-28)
Winc 0.4.0 plugin check/pack: 0 errors / 0 warnings. 223 packed files, 161 JAR hashes verified;
full ZIP 125,114,516 bytes SHA256 7a2ff51fb06cb58b8591dc1ee6cd1004be5146ffc36e3c5841825a6d611eb635.
Real Temurin 21.0.13.1+2: Metals 1.6.9 initialize, workspace/configuration and clean shutdown/exit.
Go unit tests and go vet pass. Windows x64 PE cross-compiled but not executed; Linux x64 used.
The next round remains unstarted pending its Feishu goal announcement.
