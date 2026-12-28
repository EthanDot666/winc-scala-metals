# Development roadmap

## Round 1 (announced via Feishu 2026-12-28 20:07–20:08 UTC+08)
- Register Metals 1.6.9 in Winc 0.4.0; adapt prior native launcher and preserve 161 pinned Maven JARs.
- Auto-detect JDK 17+ and provide location selection, independent project JDK, heap and server options.
- Map 46 settings where host and server support them; document differences from VS Code.
- Build Windows and Linux x64. Verify Winc CLI check/pack, real LSP startup/config/shutdown, dependency hashes.

## Round 2 — announced via Feishu 2026-12-28 20:12–20:13 UTC+08, in progress
- Test a real synthetic sbt Scala 2.12 project build import and completion, hover, external dependency definition, diagnostic/inlay hints; assess native BSP vs Bloop memory. Verify the exact Winc stable settings restart paths, prevent stale configuration and optimize startup.
- Announce specific next-round goals to Ethan through the parent Dot in Feishu before work starts, and continue autonomously after that acknowledgment.

### Round 1 verification (2026-12-28)
Winc 0.4.0 plugin check/pack: 0 errors / 0 warnings. 223 packed files, 161 JAR hashes verified;
full ZIP 125,114,516 bytes SHA256 7a2ff51fb06cb58b8591dc1ee6cd1004be5146ffc36e3c5841825a6d611eb635.
Real Temurin 21.0.13.1+2: Metals 1.6.9 initialize, workspace/configuration and clean shutdown/exit.
Go unit tests and go vet pass. Windows x64 PE cross-compiled but not executed; Linux x64 used.
Round 2 announcement has since been completed.

### Round 2 results — 20:25 UTC+08, 2026-12-28
- Fresh synthetic workspaces with sbt 1.12.0, Scala 2.12.20, SpinalHDL 1.12.0.
  Actual server choice verified from build logs. sbt bspConfig generated the
  connection and actual 100 MiB-heap relay spawned sbt build JVM; no completed
  direct BSP connection. Bloop exported main/test/build .bloop configs in 56s;
  Scala/Spinal dependencies verified in real classpath. Bloop startup blocked
  by host Unix socket Operation not permitted. No risky TCP listener substitute.
- Independent real sbt runMain smoke.Main compiled three files and returned 42,
  exit 0 (17.67s). Bloop import peak sample 1,059,640 KiB (1034.8 MiB):
  launcher 4,232; Metals 409,376; temporary sbt 646,032 KiB. Standalone runMain
  sampled Java peak 646,900 KiB. These do not establish connected idle RSS or
  Windows memory.
- Real fallback Scala 2.12.20 configuration effective after workspace/configuration.
  Hover, same-file definition, completion, inferred type inlay hints and clean
  shutdown passed twice; syntax diagnostics not verified. Cross-file and
  dependency definition and typed diagnostics need connected target.
- Added reproducible test scripts, exact boundaries, and memory/process role
  documentation. No binary changed this round; do not publish a redundant
  125 MB package. See tests/README.md.

## Proposed round 3 — pending Feishu announcement
Improve JDK/sbt tool autodetection: enumerate all PATH entries, numerically rank
JDK versions, support older project JDK separately from Metals JDK 17+, offer
sbt launcher detection/browse with explicit path role. Add startup diagnostics
and tests for path spaces, invalid explicit values, portable Winc fallback and
config restart behavior. Explore native Winc stable integration safely;
full BSP test remains pending a host supporting local IPC. Announce before start.

## Round 3 — Feishu announced 2026-12-28 20:30 UTC+08
- JDK/PATH detection, separate project JDK, sbt executable selection and startup
  diagnostics in progress. Public distribution audit in parallel. Exact Maven
  source/POM/notice material collected (159/161 source classifiers; two empty
  or aggregate JARs), full JOL tag, H2 license, license evidence and discrepancy
  notes. Supplement attached to v0.1.0 without replacing the binary ZIP.
