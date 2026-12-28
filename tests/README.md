# Round 2 integration tests (2026-12-28)

All test workspaces are synthetic. They use Scala 2.12.20, sbt 1.12.0,
SpinalHDL core 1.12.0, Temurin JDK 21.0.13.1+2 and the exact v0.1.0 launcher
and Metals 1.6.9 package. Fresh workspace/home per attempt, shared dependency
cache when appropriate. No user/company project. Tests use the standard
JSON-RPC method/capability style from Winc 0.4.0 stable, but do not boot
the actual desktop editor.

## Results and limitations

| Test | Actual result |
| --- | --- |
| Real LSP initialize/configuration/shutdown | Pass (Round 1, reused in Round 2) |
| Direct sbt BSP | Plugin setting selected native BSP, ran sbt bspConfig; initial Unix socket boot error, and with sbt documented no-shell-server/force-start options the BSP config generated in 6.79s; actual sbt BSP relay and sbt build JVM loaded project; no completed BSP connection |
| Bloop | Plugin setting selected sbt bloopInstall; successfully exported main/test/build configurations in 56s; main config verified Scala 2.12.20, SpinalHDL 1.12.0 dependency, 18 classpath entries; Bloop server launch then hit Java UnixDomainSockets.socket0 Operation not permitted |
| Independent sbt runMain smoke.Main | Real 3-file compile and execution, printed 42, exit 0, 17.67s |
| Presentation compiler fallback | Real server reported no build target, initially 3.3.8 and then configured Scala 2.12.20; hover, same-file definition, completion, inferred-type inlay hints, shutdown all passed twice |
| Diagnostics | Unverified in fallback: two invalid edits yielded only empty diagnostics; full type mismatch diagnostic needs an actual BSP target |
| Cross-file and SpinalHDL dependency definition | Not verified this round because neither BSP transport fully connected |
| Windows UI and end-to-end resources | Not verified |

Host blocks Unix domain sockets even for the independently approved synthetic
test. The default native sbt BSP and Bloop daemon use them. The isolated
cloud-only test options do not change the editor or user's projects.
No alternate TCP listener was opened: the official
[sbt security advisory GHSA-943m-f264-54p4](https://github.com/sbt/sbt/security/advisories/GHSA-943m-f264-54p4)
covers TCP BSP in sbt 1.12.0; normal Windows named-pipe/local mode remains
the recommended deployment. Do not enable TCP to work around this cloud
limitation; nor should you disable Windows shell server autostart to use native BSP.

## Memory evidence (Linux RSS samples, not heap or Windows totals)

Peak sampled during the successful sbt-to-Bloop configuration export: 1,059,640 KiB
(approximately 1034.8 MiB). Composition: launcher 4,232 KiB (4.1 MiB),
Metals JVM 409,376 KiB (399.8 MiB), temporary sbt import JVM 646,032 KiB
(630.9 MiB). At Bloop connection failure, launcher 4,236 KiB and Metals JVM
472,152 KiB remained. Bloop itself never established a live daemon in this
run, so this is not a stable indexed Bloop memory total. Independent sbt
runMain peak sampled Java RSS: 646,900 KiB (631.7 MiB).

The direct sbt BSP config launched xsbt.boot.Boot -bsp with -Xms100m
and -Xmx100m and then an sbt build JVM, so the presence of three java.exe
processes can have a distinct explanation in each mode:
Metals + sbt BSP relay + actual sbt server (direct), or Metals + Bloop +
temporary sbt import/user compile (Bloop). The 100 MiB is a heap setting,
not measured RSS. Direct stable idle RSS, Bloop stable idle RSS, concurrent
runMain while connected and remaining processes after a real stable Winc
Stop LSP were not available to compare, so no conclusion about which mode
uses less memory is made.

## Rerun (Linux)
Use a JDK 17+ and normal access to Maven Central. Test output is written
to a fresh path and may take several minutes. Set JAVA_HOME and provide
new scratch directory paths for --work; --cache can be shared across attempts.

    python3 tests/sbt_integration.py --mode sbt --work /tmp/metals-sbt-new --cache /tmp/metals-test-cache
    python3 tests/sbt_integration.py --mode bloop --work /tmp/metals-bloop-new --cache /tmp/metals-test-cache
    python3 tests/runmain_smoke.py --source /tmp/metals-bloop-new/workspace --work /tmp/metals-run-new --cache /tmp/metals-test-cache
    python3 tests/presentation_smoke.py --work /tmp/metals-presentation-new --cache /tmp/metals-test-cache

The --use-env-proxy test flag uses the cloud computer's preconfigured HTTP
proxy and its trusted CA in a private test-Java trust store (no credentials
printed or committed). If there is no cloud socket support, the cloud-only
--no-shell-server flag enables documented sbt behavior, useful for ordinary
sbt tasks and Bloop configuration export but not proof of direct BSP. Never
alter real user projects to reproduce a restricted cloud host.


## Round 4 official Windows CI

- [First run](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52297895663): actual Windows Go test failed because canonical path spelling can differ, despite correct JDK identity. Unit assertions now use `os.SameFile`.
- [Second run](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52298214418): passed Windows native Go test/vet/build, discovery and real `java -version` with a spaced JDK path and verified official sbt.bat path; Metals LSP initialize/configuration/shutdown passed. Native sbt 1.12.0 **bspConfig succeeded in 24s**. However the BSP relay did not connect: Metals 1.6.9 `BspServers.scala` adds a `file://` prefix to an encoded Windows `-Dsbt.script`, and sbt 1.12.0 tried to execute `file://D:\\...\\sbt With Spaces\\...\\sbt.bat` literally, yielding Windows CreateProcess error 2. See [Metals source](https://github.com/scalameta/metals/blob/v1.6.9/metals/src/main/scala/scala/meta/internal/bsp/BspServers.scala#L85-L99). This is an observed compatibility problem **specific to the native BSP script handoff**; it does not invalidate the discovery menu or preceding sbt invocation. The test never opened TCP, and no full semantic validation passed for a connected target. Windows peak sampled working set before import failure 885,524 KiB (~865 MiB): launcher 6,480; Metals 401,712; main sbt 456,124; other children 21,208 KiB. This is a transient sampled peak, not stable indexed idle memory.
- [Third run](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52300783171): Windows native Go test/vet/build, actual spaced JDK/BAT detection and Metals stdio smoke again passed. Setting `sbtScript` blank changed the generated relay classpath to the project's `.bsp/sbt-launch.jar` and `bspConfig` succeeded in 15s. **It did not fix the error**: sbt still discovered the spaced `sbt.bat` from the runner PATH and generated the same URI-encoded `-Dsbt.script`, so Metals added `file://` and sbt reported Windows CreateProcess error 2 six times. No connected build and no full-project hover/definition/completion/diagnostic/inlay assertions passed. Peak sampled working set 880,824 KiB (~860 MiB): launcher 6,492; Metals 388,560; sbt 471,596; other children 14,176 KiB. Blank alone is not a demonstrated solution. A future isolated test can choose a physical no-space sbt installation path (and ensure no conflicting spaced executable on PATH), regenerate only the synthetic `.bsp`, and validate local IPC and full semantic requests. Until verified, use the default Bloop preference rather than promising a direct-BSP workaround; do not silently rewrite a user's explicit executable or open TCP.

Exact failure evidence is retained in the Actions run artifacts (7-day retention). The important result lines and process samples above are durable in this repository. The Windows validation workflow is manually dispatched and does not release binaries. No GUI was tested.

## Round 5, first Bloop run

[Windows default Bloop run](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52302943854)
exercised official Bloop v2.1.2 with actual local-domain socket BSP. The BSP trace
identified `displayName=bloop`, `build/initialize`, and `workspace/buildTargets`.
`sbt bloopInstall` succeeded in 15s; connected in 7.29s, imported in 0.23s and
indexed in 15s (43.02s elapsed). Three Scala files really compiled. The test's
first definition probe was incorrectly positioned on `twiceValue`, not
`Library.twice`; returning Demo.scala was correct for that position. The hover
probe had the same positioning weakness. The run is a real build connection and
compilation, not a full semantic pass. Subsequent assertions did not run.
A corrected exact-call test checks each assertion separately and always attempts
normal LSP shutdown after checks. The code does not suppress the actual upstream
semantic-token refresh warning (LSP4J UnsupportedOperationException); Winc stable
advertises that capability, so the transport test preserves it.

Observed Windows sampled working sets (not exclusive/private memory): import
peak 1,031,692 KiB, including sbt build JVM 603,028 and Metals 407,832 KiB. The
sample 10s after indexing: Bloop JVM 479,748, Metals 666,536, launcher 6,692,
conhost children 14,092 KiB, total 1,167,068 KiB (~1,140 MiB). Compilation was
just finishing, so this is not a long-term settled idle memory measurement.

[Second Bloop run](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52303688958)
corrected cursor positions and completed every independent assertion plus normal
shutdown. Server connection verified, actual cross-file and SpinalHDL dependency
locations returned. Cross-file lookup had a logged PC/semanticdb-miss and
fallback guess; therefore do not claim it was a verified semantic lookup.
Hover returned null, completion empty, inlay hints empty, and no deliberate type
mismatch diagnostic was observed. The probe happened before the initial compiler
bridge/compilation finished (query at 13:23:34; compile completion 13:23:41),
and the same upstream `refreshSemanticTokens` UnsupportedOperationException
was logged. The next targeted validation waits for actual compile completion and
15 seconds settling before probing, preserving the real Winc capability set.

Concurrent real sbt runMain compiled three files, printed 42, exit 0. Sampled
peak working set 1,705,888 KiB (~1.63 GiB): Metals 695,248, Bloop 450,496, user
sbt 539,576 and launcher/conhost 20,568 KiB. At actual normal LSP shutdown plus
3 and 11 seconds no launcher or tracked Java descendants remained. This is a
real lifecycle observation of the managed process tree, not an assertion that
all other Java processes on a user's computer stop.

### Final paired Windows results (same code revision 26e3abb)

- [Bloop v2.1.2, success](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52304890335): actual connected server trace, import/index elapsed 49.25s, initial Scala compile completed 63.06s.
- [Direct sbt 1.12.0, success](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52305650289): actual official distribution extracted at `D:\\a\\_temp\\sbt-nospace`, no conflicting spaced BAT on per-step PATH. Relay argv was `-Dsbt.script=D:\\a\\_temp\\sbt-nospace\\sbt\\bin\\sbt.bat` without `file://`; actual log `sbt server started at local:sbt-server-0e60659049c7ab2d389d`, trace `displayName=sbt`, build/initialize and workspace/buildTargets observed. The active.json endpoint file was not found, but the local endpoint log is direct evidence. Import/index elapsed 48.11s; initial compile 56.66s.

Both passed all six independent assertions **after actual first compilation and 15s settling**, preserving the same old client/launcher capabilities: hover returned `def twice(x: Int): Int`, `Library.scala` cross-file definition at line 2, SpinalHDL source `Component.scala` line 73, 5 completion candidates, 2 inferred type hints, and actual mismatch `found: Int; required: String` (two diagnostic notifications). No fallback warnings for the two definition probes; specific PC vs semanticdb source was not proven. Both concurrent `runMain smoke.Main` commands printed 42 and exited 0. Both normal shutdowns had no tracked descendants at 3s and 11s. The same upstream semantic-refresh exception was logged after compile in both but did not block any assertion. No workaround bridge change was necessary.

WorkingSetSize in KiB, process-tree aggregate includes shared memory and conhost/cmd children. These are short samples on independent machines, not long-term idle or total unique RAM:

| Metric | Bloop | Direct sbt |
|---|---:|---:|
| Import/index peak | 1,093,800 | 1,639,456 |
| Peak through first compilation | 1,158,916 | 1,725,976 |
| Sample 15s after actual first compilation | 1,139,176 | 1,681,440 |
| Sample after semantic requests | 1,280,088 | 1,837,072 |
| Concurrent independent sbt runMain sampled peak | 1,814,888 | 2,079,132 |

15s process-role evidence: Bloop launcher 6,592; Metals 638,776; Bloop 479,728; conhost 14,080 KiB. Direct launcher 6,568; Metals 655,272; sbt BSP relay 199,224; sbt build JVM 792,360; cmd/conhost 28,016 KiB. Direct uses an extra active Java relay (three Java JVMs vs two with Bloop) and approximately 48% greater aggregate working set at this sample. The concurrent user task peak is 1.731 GiB Bloop and 1.983 GiB direct. The observations do not justify changing default Bloop to native BSP for lower RAM.

The exact tested runtime remains v0.2.0, no changed package. CI artifacts contain the synthetic summaries/logs (retention seven days); important evidence is now recorded durably here. UI/keybindings still require actual Winc GUI validation.

## Round 6: verified JVM caps, Windows Bloop

Same code revision `5005caa`, same synthetic project and Temurin 21 / sbt 1.12.0 /
Bloop 2.1.2; official standard Windows runners with fresh workspaces. Actual
process command flags and `jcmd VM.flags` confirmed both requested caps (not
just config values). Both use `-Xms128m`, G1GC, and ActiveProcessorCount=4.

- [Baseline](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52306986449):
  Metals MaxHeapSize 1,073,741,824 bytes; Bloop 805,306,368 bytes.
- [Lower](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52307709693):
  Metals MaxHeapSize 805,306,368 bytes; Bloop 536,870,912 bytes.
- Actual command lines also contained the expected `-Xms128m` and per-process
  `-Xmx` flags; only heap/GC/CPU evidence was recorded, not entire commands.
  InitialHeapSize 134,217,728 bytes for each JVM across both runs. All six
  semantic checks passed twice, independent real sbt runMain printed 42 and
  exited 0, no OOM, normal shutdown, no tracked descendants 3s/11s afterward.

| Metric | Baseline (KiB) | Lower (KiB) |
|---|---:|---:|
| Import/index sampled peak | 977,072 | 899,432 |
| Peak through initial compile | 1,105,504 | 1,208,484 |
| Initial compile +15s | 1,169,808 | 1,152,260 |
| After semantic interactions | 1,302,496 | 1,301,364 |
| Concurrent runMain sampled peak | 1,774,016 | 1,801,432 |

Elapsed import/index 53.08 / 55.81 seconds; first compile completed at 66.66 /
70.66 seconds. 15s role measurements: baseline Metals 667,596 / Bloop 481,596 /
launcher 6,556 / conhost 14,060 KiB; lower Metals 644,864 / Bloop 486,860 /
launcher 6,572 / conhost 13,964 KiB. The two maximum heaps decreased a combined
512 MiB; actual working-set aggregate decreased only 17.14 MiB at the +15s
sample, 1.5%. Later samples were essentially equal or higher. Independent
machines and one run/profile do not establish a performance difference or
long-term idle RAM guarantee. No rational basis to continue blindly reducing
heap caps here; production defaults are unchanged.

Upstream exact `BloopRifleConfig.scala` in the 2.1.2 source JAR shows built-in
Java opts include ZGC/uncommit, stack size and inline options, no `-Xmx`. Metals
1.6.9 `BloopServers.bloopConfig` replaces the entire `javaOpts` list when
`bloopJvmProperties` is nonempty; this is why the controlled profile (only
`-Xms`, `-Xmx`, ActiveProcessorCount) actually ran G1GC. A future independent
controlled comparison of upstream default GC/uncommit options plus explicit
heap caps is appropriate for longer idle measurement; it is not a result of
this round. Winc plugin already exposes these settings; no production code
changed and no duplicate release was built.

## Round 7: equal-heap natural idle, G1 versus Bloop upstream ZGC options

Both official Windows jobs at revision `a7b5974`, fresh identical synthetic
projects, Temurin21 for the full language service, same Metals/Bloop Xmx
1024/768 MiB and both Xms128 MiB/4 CPU. Metals remains G1. The ZGC profile adds
all seven exact Bloop Rifle 2.1.2 built-in default options to the same Bloop
heap/CPU list; this is a comparison of the official option profile, not an
isolated claim about GC algorithm alone.

- [G1 control 52309325069](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52309325069),
  success: jcmd actual `UseG1GC=true`, Xms128/Xmx768 for Bloop, Xmx1024 for Metals.
- [ZGC 52310518228](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52310518228),
  success: Bloop live jcmd actual `UseZGC=true`, `ZUncommit=true`,
  `ZUncommitDelay=30`, `ZCollectionInterval=5`, ThreadStackSize4096, MaxInlineLevel20,
  Xms128/Xmx768/4 CPU; Metals still G1/1024. Independent Windows Temurin17.0.21.1
  startup probe exit0 and the same heap/ZGC/uncommit flags; no full JDK17 LSP claim.

Initial 6/6 semantics each, actual restored compile and cleared previous diagnostics
verified before idle. Pumped LSP responses without initiating user edits/requests
or forcing GC for 120 seconds, sampled at 0/30/60/120 targets. Reactivation repeated
6/6 each (0.56s G1, 0.98s ZGC), actual `runMain smoke.Main` 42/exit 0, shutdown
pass, no tracked Java/launcher descendants at 3s/11s.

| Time | G1 total working set KiB | ZGC total working set KiB | G1 private allocation/commit KiB | ZGC private allocation/commit KiB |
|---|---:|---:|---:|---:|
| 0s | 1,282,832 | 1,877,508 | 1,333,092 | 1,234,300 |
| 30s | 1,236,272 | 1,364,808 | 1,294,596 | 1,205,008 |
| 60s | 1,235,536 | 1,356,468 | 1,294,212 | 1,187,744 |
| 120s | 1,019,324 | 1,237,276 | 1,294,852 | 1,196,412 |

Bloop alone at120s: G1 working set 383,204/private commit 516,840 KiB; ZGC
560,472/407,596 KiB. Thus ZGC total private allocation was ~96 MiB lower but
reported total working set ~213 MiB higher, and Bloop private allocation ~107 MiB
lower. Total working set is aggregate `Win32_Process.WorkingSetSize` and can
include shared/mapped pages; private allocation uses `PrivatePageCount` as the
private commit indicator, not physical resident usage. Do not assert either
represents exclusive RAM or equate it to the Task Manager active-private working
set column. Microsoft's `PROCESS_MEMORY_COUNTERS_EX2` distinguishes commit charge
and private working set. Working-set reductions with roughly unchanged private
commit are not proof of heap uncommit; the OS can change page residency.

G1 vs official ZGC profile import/index time 60.08 / 51.36s, initial compile
78.91 / 65.41s, peak through initial compile 1173.53 / 1698.60 MiB, concurrent
runMain sampled peak 1567.38 / 1676.27 MiB. Independent machines, one short run
per profile; no general performance, long-term idle or large-project guarantee.
The immediate post-reactivation memory sample is subject to the 2s process
snapshot cache (both reactivations finished within 1 second); not a verified fresh
working-set jump. The subsequent concurrent samples are actual repeated polls.

Result: ZGC profile is usable, but the counters diverge and do not support an
unconditional memory-saving recommendation. Keep production settings unchanged;
existing v0.2.0 JSON settings suffice. No new installer or release.
