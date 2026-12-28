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

### Round 3 verification
- Native Go launcher v0.2.0: tests for JDK 8 project versus 17+ server, JAVA_HOME
  precedence, enumerating PATH, invalid explicit path (no fallback), numeric
  version ordering, paths with spaces and sbt executable discovery. Go test/vet
  passed. Windows x64 cross-compiled; Linux x64 actually ran Temurin JDK 21.
- Actual `--check` prints JDKs, heap and preference, starts only `java -version`.
  Real Metals 1.6.9 initialize/workspace-config/shutdown smoke passed.
  Winc stable source restart path resets launch config and waits for old process;
  no GUI/Windows test was possible. Both versions expose 46 native settings.
- Official stable CLI check/pack: 0 errors/0 warnings, 223 files, all 161 JAR
  digests unchanged, both executable formats, ZIP CRC. v0.2.0 installer
  125126269 bytes SHA256 5c174c7edc5d2aab39d3ba0237b9a70af1335498ace6709d3a426285173ab3f1.
- Source notice supplement 42129255 bytes SHA256
  14ea287f9fc821629b39defbf50bcac6e7c51f2bd530aae7481147f8390c6722,
  563 entries; exact source digests (159) and additional copyright digests (17)
  all verified; supplement also applies to v0.2.0 because the runtime JARs match.
  Upstream Coursier POM/tag mismatch and Unroll POM-declared MIT with no separate
  copyright header are explicitly documented. No original release replaced.

## Round 4 — Feishu announcement 2026-12-28 20:43 UTC+08
Test the native Windows x64 launcher on an official standard Windows Actions
runner using a synthetic sbt/Scala/SpinalHDL project. Pin official action
commits and sbt distribution digest. Exercise a real spaced JDK and sbt.bat,
actual stdio LSP, local named-pipe BSP, semantic requests and Windows working
set samples. No shared/private project, no credentials, no TCP BSP, no auto
release. The GUI remains untested until a real graphical environment is used.

### Round 4 outcome — 2026-12-28
- Three genuine manually dispatched official Windows runner jobs. First corrected
  a test-only casing/path-equivalence assertion; later two passed native Go
  tests/vet/build, real JDK/official sbt.bat discovery in paths with spaces,
  native Windows Metals initialize/configuration/shutdown. No GUI test.
- Native sbt BSP export succeeded with explicit spaced BAT (24s) and with
  embedded launcher (15s), but both failed relay startup due to the same
  upstream Windows `-Dsbt.script=file://...` CreateProcess error 2. Blank
  sbtScript still found the spaced BAT in PATH. No connected build target,
  no full semantic feature claim and no stable indexed memory. Sampled peak
  working sets 885,524/880,824 KiB. Source file and precise logs/links in
  tests/README.md. No TCP listener, no binary change and no duplicate release.
- Future work: Windows direct BSP with no-space installed script and no
  conflicting PATH entry; native stable plugin market manifest/CI packaging
  readiness in a distinct announced round.

## Round 5 — Feishu announcement 2026-12-28 21:13 UTC+08
- Validate default Bloop connection and full Scala/SpinalHDL semantic service on
  a fresh public standard Windows runner before drawing memory conclusions.
- Add real BSP trace-derived server evidence, executable-identified JVM role
  samples and post-shutdown process samples. Never infer server from settings alone.
- If meaningful, one separately dispatched direct sbt test using the same
  pinned official distribution extracted at a genuine no-space physical path,
  with an isolated per-step PATH and no TCP. Do not alter user environment.

### Round 5 final results — 2026-12-28
- Default Windows Bloop validation complete (52304890335), direct Windows local
  sbt BSP at physical no-space script path complete (52305650289), both same
  commit 26e3abb. Both 6/6 semantic probes passed after waiting for actual Scala
  initial compilation +15s. Bloop trace displayName=bloop and direct=sbt; actual
  direct local server endpoint log, no TCP BSP. Both runMain 42/exit 0, both
  normal shutdown 3s/11s no tracked process. Earlier partial failures documented
  as incorrect probe cursor / insufficient initialization timing, not conflated.
- Working set (KiB) Bloop vs native direct: import peak 1093800/1639456; through
  first compile peak 1158916/1725976; +15s 1139176/1681440; concurrent sbt peak
  1814888/2079132. For this isolated project Bloop had ~0.52 GiB lower sample
  after compile, 2 main Java JVMs vs 3. No long-term memory guarantee.
- The upstream Doctor HTTP wrapper refreshSemanticTokens exception persists
  but did not prevent either complete pass; preserved capability set, no binary
  modification or duplicate release. Updated installed-use guidance: default
  Bloop, complete compile before checking semantics, explicit physical no-space
  script and clean PATH for direct BSP, local only.
- Next independent announced round candidate: prepare stable market registry
  manifest and reproducible multi-platform packaging/validation.

## Round 6 — Feishu announcement 2026-12-28 (after complete Windows validation)
- Verify actual independent Metals/Bloop JVM heap caps via jcmd VM.flags on the
  genuine Windows process tree; compare existing baseline 1024/768 MiB to lower
  Metals 768 / Bloop 512 MiB, keeping JDK, synthetic Spinal project, initial heaps,
  GC selection and ActiveProcessorCount comparable. Bloop config replaces the
  complete default options list; do not mistake Xmx for total working set.
- Keep production defaults unchanged. Six real semantic assertions, time to
  initial compile, +15s working set, concurrent runMain, normal shutdown samples.
  Allocation failures or lower-profile semantic regressions stop additional load.

### Round 6 final results
- Official Windows baseline/lower CI 52306986449 / 52307709693 both success,
  exact JVM caps confirmed via jcmd: 1024/768 vs 768/512 MiB, initial 128 MiB,
  G1GC/4 CPU, same versions and synthetic source. 6/6 each, runMain 42 exit 0,
  no tracked processes after shutdown3/11s. No OOM.
- Import/index peaks 977072/899432 KiB, first compile peaks 1105504/1208484 KiB,
  compile+15s 1169808/1152260 KiB, semantic post 1302496/1301364 KiB, concurrent
  user-run peaks 1774016/1801432 KiB. A 512 MiB combined heap cap reduction
  brought only 17.14 MiB (~1.5%) less at +15s; no reason to shrink further
  from the short two-machine sample. Production defaults unchanged.
- Exact Bloop 2.1.2 Java defaults include ZGC with uncommit options, and a
  nonempty Metals `bloopJvmProperties` replaces rather than appends all defaults.
  Existing v0.2.0 settings cover both JVMs. No launcher/manifest change or
  redundant release; accurate instructions and measured evidence in README.
- Next separately announced goal: compare G1 with upstream Bloop ZGC options
  (explicit equal heap caps), idle 30/60/120s, real actual VM flags/GC,
  reactivation semantic requests and shutdown. Avoid changing defaults.

## Round 7 — Feishu announcement confirmed (after verified lower-Xmx tradeoff)
- Compare exact Bloop Rifle 2.1.2 upstream ZGC/uncommit options plus explicit
  caps against the prior G1 control, same 1024/768 MiB maximum heaps, 128 MiB
  initial heaps, 4 CPU and synthetic project. Verify actual flags and
  collector (JDK21 live; independent JDK17 startup flags probe only).
- Complete six initial semantic checks, restore successful compile/no error,
  measure natural 0/30/60/120s working set without forced GC, re-run independent
  six semantic checks on reactivation, user runMain, and normal stop 3/11s.
  Private commit is optionally recorded but is not resident memory.
- No production default changes or redundant release. Short synthetic sample
  only; no guarantee of long-term memory return or larger project behavior.

### Round 7 final results
- Official Windows G1/ZGC #52309325069 / #52310518228 both success, exact JVM
  flags via jcmd, same explicit caps and project. Independent Windows JDK17.0.21.1
  flags probe passed; full runtime JDK21. Initial 6/6, restored compile/diagnostic
  clear, natural 0/30/60/120s, reactivation 6/6, actual runMain42/exit0, normal
  stops and no tracked descendants 3/11s. No forced GC.
- Total WorkingSetSize (KiB) G1 1282832,1236272,1235536,1019324; ZGC
  1877508,1364808,1356468,1237276. Private allocation/commit indicator at120s
  G1 1294852, ZGC 1196412 KiB. ZGC private commit lower ~96 MiB but reported
  working set higher ~213 MiB. Counters differ; do not claim exclusive RAM or
  equate to Task Manager private working set. Single samples, no general guarantee.
- No need for further GC profiles or production setting changes. No duplicate
  binary release. Exact user-facing profile and caveats in README.
- Next independent announced round candidate: Winc official stable market
  registry schema and reproducible packaging validation, Windows/Linux x64 first,
  no unsupported arch claims or actual registry PR.

## Round 8 — Feishu announcement confirmed (Registry preparation)
- Build deterministic v0.3.0 candidate native launcher archives and combined
  x64 installer; all 161 original Maven hashes, Go1.27.5, exact action commits,
  official pinned Winc package hashes, corresponding source/notice supplement.
- Actual registry validator confirms both x64/arm64 required for each OS, not
  just a permissive schema. Initial tracked x64-only draft is blocked; four
  candidate binaries are experimental until true real Windows/Linux native
  architecture validation. No Registry PR or nightly.
- Native official Windows ARM64 Microsoft JDK21 ZIP exact vendor SHA (Temurin
  does not offer that Windows ARM64 release); x64/Linux ARM64 Temurin21.
  Check PE/ELF machine identity, actual Java/Go architecture, stable Winc check,
  actual bundled native dependencies/local IPC and real LSP/Bloop semantic suite.
- Registry placement `.winc-bin` differs from the combined `runtime` layout;
  both preserve actual discovery and the portable/custom path fallback.


### Round 8 final results
- Two independent builds via pinned Go1.27.5/GitHub Actions reproduce all
  archive bytes and validate all original 161 Maven JARs, source supplement
  checksum/inventory, Go/third-party license notices, exact official Winc
  Registry validator. Combined x64 preserved. No registry PR/submission.
- Native CI first four targets #52315171255: Linux x64 and ARM64 fully pass
  Bloop suite 6/6, while Windows x64 passes full Bloop and packaged layout.
  Linux daemon remains after 11s, documented. Windows ARM64 default Bloop
  explicitly fails its transitive csjniutils 0.3.3 AMD64 DLL load.
- Final targeted Windows #52317894514 green: actual JNA Windows local IPC,
  native JDK, real stable Winc CLI, x64 Bloop and Windows ARM64 direct sbt
  official physical no-space script, 6/6, runMain42 exit0, shutdown 11s empty.
  Optional shaded Coursier Zstd native failure on all platforms is recorded
  separately; LZ4 Windows ARM64 JavaSafe fallback passed. No fake native DLL.
- Release three default-compatible architecture assets and combined x64, plus
  explicitly labeled conditional Windows ARM64 direct-only attachment,
  preserving corresponding source/notice supplement. Current market validator
  blocks Windows ARM64 absent: default-mode install requires a native guard
  or user-facing configuration mechanism before full market readiness.
- Next independent round proposal: safe native Windows ARM64 launcher guidance
  and explicit configuration preflight for direct BSP; actual Windows
  native regression and formal four-architecture validator only when user
  cannot silently enter broken default Bloop. No marketplace submission
  without separate approval.


## Round 9 — Feishu announcement confirmed (Windows ARM64 preflight)
- Native ARM64 only: fail-closed direct sbt startup and actual PE architecture
  checks, local physical no-space sbt.bat and PATH conflict checks, no-global
  edits, no TCP opening and no silent user-setting changes. Validate effective
  workspace configuration; visible plugin/README guidance.
- Native positive/8 negative preflight, live conflicting LSP configuration
  rejection, true ARM64 direct sbt semantic suite and x64/Linux regressions.
  Combined x64 and original source supplement retained; market four-target
  pin only on verified native result, no PR.


### Round 9 native acceptance
- Actual four-platform CI #52321802261 all green; 8 wrong configuration cases
  reject on ARM64 before JVM, live conflicting workspace configuration
  aborts with guidance; native JNA, direct/local sbt and semantic 6/6 passed,
  x64 and Linux Bloop regressions passed. No change to global environment.
- Four verified platform pin set permitted with explicit Windows ARM64
  direct-only setup in manifest/README and runtime guard. Actual official
  schema/validator dry-run required again before release. No Registry PR.
- Next independent proposal: Linux Bloop daemon lifecycle and safe user
  cleanup options, distinguishing this session's daemon from shared or
  unrelated Java processes; do not kill other workspaces.

## Round 10 — Feishu announcement confirmed (Bloop lifecycle)
- Actual upstream Metals 1.6.9 `build-disconnect` vs
  `build-disconnect-and-shutdown` and Bloop Rifle 2.1.2 address semantics;
  identify same-user shared daemon, not infer ownership from PID/parent.
- Synthetic private-home actual Linux/Windows x64, same workspace reopen,
  separate simultaneous workspace clients, real BSP compile/diagnostic and
  hover/definition before/after normal disconnect/close. Explicit stop tested
  only after all other created clients exit and private home verified.
- No global or arbitrary process termination, no TCP, no automatic stop if
  production ownership/absence of other clients cannot be proven. Document
  possible risks, no unnecessary release.


### Round 10 final — feature work paused
- Exact Metals/Rifle source shows official disconnect-and-shutdown is a
  daemon-address-wide ng-stop, not workspace scoped. No atomic idle-owner
  guard or reliable active-client enumeration in exposed Rifle API.
- Windows v0.4.0 native x64 #52326786351: two separate clients share one
  daemon, plain disconnect leaves the other workspace compiling; closing the
  original daemon-launching editor kills its daemon and B auto-reconnects to
  another, with verified compile/diagnostics/hover/definition. Explicit stop
  succeeds in synthetic isolated home only after all other test clients exit.
- Linux #52326786351 retains same PID/birth after normal shutdown and same
  workspace reopen succeeds. A distinct B project connects/indexes/compiles;
  an overly specific optional Imported build log assertion stopped the test.
  Final approved Linux-only #52328950713 retained daemon at 11s (508868 KiB)
  and A2 connected/indexed/buildTargets, but subsequent semantic response
  timed out (compiler retry log). Linux shared-close and explicit-stop
  stages unverified, no more retries. No automatic stop or binary release.
- [Bloop lifecycle and safe memory management](BLOOP-LIFECYCLE.md) records
  evidence, limitations and source links. [Finite feature-complete contract](FEATURE-COMPLETE.md) records implemented product scope and remaining
  actual Windows Winc GUI acceptance; further feature expansion paused.
  Only maintenance for reported/reproducible problems and formal stable
  upstream updates. Market review requires separately authorized submission.
