# Winc Registry preparation — v0.4.0 four verified architecture pins

**Not submitted or listed in the marketplace.** The current draft pins all
four architecture-specific archives, with clearly documented Windows ARM64
direct sbt BSP-only preconditions. The native launcher now rejects invalid
settings before Java and conflicting effective host settings during LSP.
The verified native build and guard evidence allows the four-architecture
official validator to pass; that is not a marketplace acceptance or GUI test.
The Winc manifest's localized plugin description and native BSP setting
explicitly flag Windows ARM64 direct-only; Bloop remains unavailable there.
See [actual native CI](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52321802261)
and README's v0.4.0 guidance. The x64 combined installer and dependency source
supplement remain intact.

## Historical v0.3.0 evidence (initially blocked)

**Not submitted, not listed in the marketplace.** `plugins/scala-metals/plugin.json`
currently pins the x64 and Linux ARM64 candidates. The actual pinned official validator
rejects this draft with `Missing prebuilt programs — windows-arm64`.
The four-target experimental manifest and cross-built binaries are generated in
`dist/registry` for actual standard-runner architecture tests, not a claim that
ARM64 is already supported. Only after native validation may the confirmed list
expand, and any official review/submission would be a separate decision.

The first-party Go launcher is built from this repository's source by GitHub
Actions; the original 161 third-party JARs are exact independent Maven releases
verified against DEPENDENCIES.json, not rebuilt from source here. Corresponding
upstream source and notices (159 source classifiers, JOL full source tag, and
original POM/notice evidence, including documented discrepancies) are provided
with the Release. Registry maintainers may review this dependency/source model.
The official Registry requires both x64 and ARM64 per declared OS and a complete
source/build record; a successful JSON schema check alone is not compliance.

An external native-resource inventory found Windows ARM64 JNA 5.19.0 and
windows-jni-utils 0.3.4 resources, but ipcsocket 1.8.0 only ships an x64 Windows
JNI DLL (its default named-pipe implementation can use JNA). File-tree-views
native resources are x64-only and LZ4 Windows native resources lack ARM64.
The tests exercise actual local IPC, LZ4 fallback, JNA, file-tree-view and real
Metals/Bloop project semantics instead of inferring support from Go builds.
A separately probed optional shaded Coursier Zstd stream produced an upstream
JNI linkage error even on known-working Linux x64; native CI records that
optional result without confusing it with actual Metals project operation.
No additional native JARs are fabricated or substituted.

## Native validation evidence

[First four-target CI](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52315171255):
actual package hashes match independently reproduced local builds. GitHub-hosted
Linux x64 and ARM64 both pass native JDK/Go/Winc, JNA/LZ4 JNI, Unix-domain local
roundtrip, market initialize/shutdown, Bloop BSP build import, all six semantic
assertions and concurrent independent sbt runMain42. Windows x64 also passes
market and combined layout LSP and full Bloop suite twice; the standalone
JNA named-pipe probe initially lacked the Windows client prefix and then
found the pipe absent before the async accept created it (error 2).
A bounded local retry is added to eliminate that launch race. On Windows
ARM64 the native Microsoft JDK21 + Go + Winc stable CLI + market LSP smoke and
sbt bloopInstall passed, but Bloop 2.1.2's separate JVM loaded an AMD64
csjniutils-0.3.3.dll, causing a definitive native load error before BSP could
connect. JNA/known-folder and JavaSafe LZ4 roundtrip in the Metals runtime
passed. This is an upstream dependency issue, not a Go cross-build failure.
The optional shaded Zstd linkage failure on all four platforms was recorded.

Linux Metals shutdown passed, but the independently started Bloop process
remained at the 11s observation (x64 563660 KiB, ARM64 552560 KiB RSS).
Windows x64 had no tracked descendants at 11s. These are isolated CI snapshots,
not a guarantee that a daemon always exits. No actual Winc GUI testing.

[Targeted Windows CI](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52316718925): x64 repeated 6/6 with normal shutdown.
ARM64 direct alternative did not reach sbt because test Python copied the
case-insensitive Windows environment to a plain dict then looked up SystemRoot
instead of SYSTEMROOT. Both probes are fixed for a final targeted attempt.

## Final targeted native evidence

[Final Windows run 52317894514](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52317894514):
both native Windows jobs green after the test-only prefix/race/environment
corrections. x64 Bloop and native ARM64 **direct sbt** local named-pipe BSP
both pass JNA local roundtrip, Windows KnownFolder, real market LSP, build
targets and six semantic assertions, concurrent independent runMain42 exit 0,
normal shutdown and no tracked processes at 11s. ARM64 uses Microsoft
OpenJDK21 ARM64 and an exact official sbt 1.12.0 physical no-space script;
Bloop remains incompatible on native Windows ARM64. No user environment or
production library was changed.

A separately named Windows ARM64 direct-only conditional runtime attachment
has exactly the CI-tested SHA. No tracked Windows ARM64 default-mode market
pin, since install-time architecture-specific BSP choice cannot be guaranteed
by the current stable Winc manifest; the true official validator still rejects
the three-architecture draft. The four-architecture candidate schema success
is not formal registration. The README and release notes specify safe
manual setup and known limitations. No registry fork, review or PR.
